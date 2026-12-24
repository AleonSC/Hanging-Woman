using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Object = UnityEngine.Object;

namespace HangingWoman.EditorTools
{
    /// <summary>
    /// Assembles Assets/Scenes/Street.unity from the Blender models and Assets/Data/*.json.
    /// Runs by itself the first time the project is opened; afterwards use the menu "Hanging Woman/Rebuild Scene".
    /// </summary>
    public static class ProjectBuilder
    {
        const string ScenePath = "Assets/Scenes/Street.unity", Models = "Assets/Art/Models/", Textures = "Assets/Art/Textures/", Materials = "Assets/Art/Materials/",
            Shaders = "Assets/Art/Shaders/", Audio = "Assets/Art/Audio", Fonts = "Assets/Art/Fonts/", Data = "Assets/Data/", ProfilePath = "Assets/Settings/HangingWomanVolume.asset";

        [Serializable] class MatDef
        {
            public string name, tex, normalTex, emissionTex, mode;
            public float normal, metallic, smoothness, emissionStrength, cutoff, wet, bright;
            public Color color, emission;
            public bool smoothFromAlbedo, twoSided, unlit;
        }
        [Serializable] class MatList { public MatDef[] materials; }

        static readonly Dictionary<string, Material> materials = new Dictionary<string, Material>();
        static readonly Dictionary<string, LightGroup> groups = new Dictionary<string, LightGroup>();
        static readonly Dictionary<string, List<Renderer>> glow = new Dictionary<string, List<Renderer>>();
        static readonly Dictionary<string, float> yawOf = new Dictionary<string, float>();
        static LayoutData layout;
        static MatList palette;

        // ------------------------------------------------------------------ first run

        [InitializeOnLoadMethod]
        static void OnLoad()
        {
            if (Application.isBatchMode) return;
            EditorApplication.update += FirstRun;
        }

        static void FirstRun()
        {
            if (EditorApplication.isCompiling || EditorApplication.isUpdating || EditorApplication.isPlayingOrWillChangePlaymode) return;
            EditorApplication.update -= FirstRun;
            if (!File.Exists(ScenePath)) Build();
            else if (EditorSceneManager.GetActiveScene().path == "" && !SessionState.GetBool("HangingWoman.Opened", false)) EditorSceneManager.OpenScene(ScenePath);
            SessionState.SetBool("HangingWoman.Opened", true);
        }

        [MenuItem("Hanging Woman/Rebuild Scene")]
        static void Rebuild()
        {
            if (EditorUtility.DisplayDialog("Rebuild scene", "This replaces " + ScenePath + " and every material in " + Materials + ". Changes made there by hand are lost.", "Rebuild", "Cancel")) Build();
        }

        /// <summary>Also callable from the command line: Unity -batchmode -executeMethod HangingWoman.EditorTools.ProjectBuilder.Build -quit</summary>
        public static void Build()
        {
            if (!Application.isBatchMode && EditorSceneManager.GetActiveScene().isDirty && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            try
            {
                materials.Clear(); groups.Clear(); glow.Clear(); yawOf.Clear();
                Step("Reading layout", 0.05f);
                layout = JsonUtility.FromJson<LayoutData>(File.ReadAllText(Data + "layout.json"));
                palette = JsonUtility.FromJson<MatList>(File.ReadAllText(Data + "materials.json"));
                Step("Materials", 0.1f);
                foreach (MatDef d in palette.materials) materials[d.name] = MakeMaterial(d);
                Step("Hooking models up to their materials", 0.2f);
                RemapModels();
                Step("Scene", 0.6f);
                BuildScene();
                Debug.Log("Hanging Woman: scene built. Press Play.");
            }
            finally { EditorUtility.ClearProgressBar(); }
        }

        static void Step(string what, float progress) { if (!Application.isBatchMode) EditorUtility.DisplayProgressBar("Hanging Woman", what, progress); }

        static T Load<T>(string path) where T : Object
        {
            var asset = AssetDatabase.LoadAssetAtPath<T>(path);
            if (asset == null) throw new FileNotFoundException("Hanging Woman: missing asset " + path);
            return asset;
        }

        static Texture2D Tex(string name) => string.IsNullOrEmpty(name) ? null : Load<Texture2D>(Textures + name + ".png");

        static void EnsureFolder(string path)
        {
            path = path.TrimEnd('/');
            if (AssetDatabase.IsValidFolder(path)) return;
            EnsureFolder(Path.GetDirectoryName(path).Replace('\\', '/'));
            AssetDatabase.CreateFolder(Path.GetDirectoryName(path).Replace('\\', '/'), Path.GetFileName(path));
        }

        // ------------------------------------------------------------------ materials

        static Material SaveMaterial(string name, Shader shader)
        {
            EnsureFolder(Materials);
            string path = Materials + name + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(shader); AssetDatabase.CreateAsset(m, path); }
            else { m.shader = shader; m.shaderKeywords = new string[0]; }
            return m;
        }

        static Shader FindShader(string name)
        {
            Shader s = Shader.Find(name);
            if (s == null) throw new Exception("Hanging Woman: shader not found: " + name);
            return s;
        }

        static void Keyword(Material m, string keyword, bool on) { if (on) m.EnableKeyword(keyword); else m.DisableKeyword(keyword); }

        static Material MakeMaterial(MatDef d)
        {
            Material m = SaveMaterial(d.name, FindShader(d.unlit ? "Universal Render Pipeline/Unlit" : "Universal Render Pipeline/Lit"));
            Color c = d.color;
            if (d.unlit) c = new Color(c.r * d.bright, c.g * d.bright, c.b * d.bright, c.a);
            m.SetColor("_BaseColor", c.gamma);                       // Blender colours are linear; the inspector's are not
            m.SetTexture("_BaseMap", Tex(d.tex));

            bool blend = d.mode == "blend", clip = d.mode == "clip";
            m.SetFloat("_Surface", blend ? 1f : 0f);
            m.SetFloat("_Blend", 0f);
            m.SetFloat("_AlphaClip", clip ? 1f : 0f);
            m.SetFloat("_Cutoff", d.cutoff);
            m.SetFloat("_Cull", d.twoSided ? (float)CullMode.Off : (float)CullMode.Back);
            m.SetFloat("_SrcBlend", (float)(blend ? BlendMode.SrcAlpha : BlendMode.One));
            m.SetFloat("_DstBlend", (float)(blend ? BlendMode.OneMinusSrcAlpha : BlendMode.Zero));
            m.SetFloat("_SrcBlendAlpha", 1f);
            m.SetFloat("_DstBlendAlpha", blend ? (float)BlendMode.OneMinusSrcAlpha : 0f);
            m.SetFloat("_ZWrite", blend ? 0f : 1f);
            Keyword(m, "_SURFACE_TYPE_TRANSPARENT", blend);
            Keyword(m, "_ALPHATEST_ON", clip);
            m.SetOverrideTag("RenderType", blend ? "Transparent" : clip ? "TransparentCutout" : "Opaque");
            m.renderQueue = blend ? (int)RenderQueue.Transparent : clip ? (int)RenderQueue.AlphaTest : (int)RenderQueue.Geometry;
            m.doubleSidedGI = d.twoSided;
            if (d.unlit) { EditorUtility.SetDirty(m); return m; }

            m.SetFloat("_BlendModePreserveSpecular", 0f);
            m.SetFloat("_Metallic", d.metallic);
            m.SetFloat("_Smoothness", d.smoothness);
            m.SetFloat("_SmoothnessTextureChannel", d.smoothFromAlbedo ? 1f : 0f);
            Keyword(m, "_SMOOTHNESS_TEXTURE_ALBEDO_CHANNEL_A", d.smoothFromAlbedo && !blend);

            Texture2D normal = Tex(d.normalTex);
            m.SetTexture("_BumpMap", normal); m.SetFloat("_BumpScale", d.normal);
            Keyword(m, "_NORMALMAP", normal != null || d.wet > 0f);

            bool glows = d.emissionStrength > 0f;
            m.SetTexture("_EmissionMap", Tex(d.emissionTex));
            m.SetColor("_EmissionColor", glows ? new Color(d.emission.r * d.emissionStrength, d.emission.g * d.emissionStrength, d.emission.b * d.emissionStrength, 1f) : Color.black);
            m.globalIlluminationFlags = glows ? MaterialGlobalIlluminationFlags.None : MaterialGlobalIlluminationFlags.EmissiveIsBlack;
            Keyword(m, "_EMISSION", glows);

            if (d.wet > 0f)                                          // rings where drops land; RainField steps the frames
            {
                m.SetTexture("_DetailNormalMap", Tex("T_Ripple_00"));
                m.SetTextureScale("_DetailAlbedoMap", new Vector2(1.6f, 1.6f));
                m.SetFloat("_DetailNormalMapScale", 0.55f * d.wet);
                Keyword(m, "_DETAIL_SCALED", true);
            }
            EditorUtility.SetDirty(m);
            return m;
        }

        static Material Effect(string name, string shader)
        {
            Material m = SaveMaterial(name, Load<Shader>(Shaders + shader + ".shader"));
            EditorUtility.SetDirty(m);
            return m;
        }

        static void RemapModels()
        {
            AssetDatabase.SaveAssets();
            string[] files = Directory.GetFiles(Models, "*.fbx");
            for (int i = 0; i < files.Length; i++)
            {
                string path = files[i].Replace('\\', '/');
                Step("Models: " + Path.GetFileNameWithoutExtension(path), 0.2f + 0.4f * i / files.Length);
                if (!(AssetImporter.GetAtPath(path) is ModelImporter importer)) throw new FileNotFoundException("Hanging Woman: not imported: " + path);
                Dictionary<AssetImporter.SourceAssetIdentifier, Object> map = importer.GetExternalObjectMap();
                bool changed = false;
                foreach (Object sub in AssetDatabase.LoadAllAssetsAtPath(path))
                {
                    if (!(sub is Material embedded) || !materials.TryGetValue(embedded.name, out Material ours)) continue;
                    var id = new AssetImporter.SourceAssetIdentifier(typeof(Material), embedded.name);
                    if (map.TryGetValue(id, out Object now) && now == ours) continue;
                    importer.AddRemap(id, ours); changed = true;
                }
                if (changed) importer.SaveAndReimport();
            }
        }

        // ------------------------------------------------------------------ models

        /// <summary>
        /// Places a model under a clean parent. Every file carries a small cube at a known spot; finding it tells us
        /// how this Unity version turned and scaled the FBX, and puts that right instead of trusting it.
        /// </summary>
        static GameObject Spawn(string model, Transform parent, string name = null)
        {
            var root = new GameObject(name ?? model);
            GameObject copy = Object.Instantiate(Load<GameObject>(Models + model + ".fbx"), root.transform);
            copy.name = model;
            foreach (Animator a in copy.GetComponentsInChildren<Animator>()) Object.DestroyImmediate(a);

            Transform probe = copy.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "_AxisProbe");
            if (probe == null) Debug.LogWarning("Hanging Woman: no axis probe in " + model);
            else
            {
                Vector3 want = new Vector3(3f, 1f, 5f), centre = probe.GetComponent<MeshFilter>().sharedMesh.bounds.center;
                Quaternion imported = copy.transform.localRotation;
                float best = float.MaxValue, bestYaw = 0f, scale = 1f;
                foreach (float yaw in new[] { 180f, 0f, 90f, 270f })
                {
                    copy.transform.localRotation = Quaternion.Euler(0f, yaw, 0f) * imported;
                    Vector3 got = probe.TransformPoint(centre);
                    float miss = Vector3.Angle(got, want);
                    if (miss < best) { best = miss; bestYaw = yaw; scale = want.magnitude / Mathf.Max(1e-4f, got.magnitude); }
                }
                copy.transform.localRotation = Quaternion.Euler(0f, bestYaw, 0f) * imported;
                if (Mathf.Abs(scale - 1f) > 0.001f) copy.transform.localScale *= scale;
                if (best > 1f) Debug.LogError($"Hanging Woman: {model} came in {best:0.0} degrees off axis. Re-export it with Blender/scripts/build.py.");
                yawOf[model] = bestYaw;
                Object.DestroyImmediate(probe.gameObject);
            }

            foreach (Renderer r in copy.GetComponentsInChildren<Renderer>(true))   // in case a remap did not take
            {
                Material[] list = r.sharedMaterials;
                for (int i = 0; i < list.Length; i++) if (list[i] != null && materials.TryGetValue(list[i].name.Replace(" (Instance)", ""), out Material ours)) list[i] = ours;
                r.sharedMaterials = list;
            }
            root.transform.SetParent(parent, false);
            return root;
        }

        static Dictionary<string, Transform> Parts(GameObject root)
        {
            var d = new Dictionary<string, Transform>();
            foreach (Transform t in root.GetComponentsInChildren<Transform>(true)) if (!d.ContainsKey(t.name)) d.Add(t.name, t);
            return d;
        }

        static Renderer Part(GameObject root, string name)
        {
            if (Parts(root).TryGetValue(name, out Transform t) && t.TryGetComponent(out Renderer r)) return r;
            throw new Exception($"Hanging Woman: {root.name} has no part called {name}");
        }

        static void Glow(string group, params Renderer[] renderers)
        {
            if (!glow.TryGetValue(group, out List<Renderer> list)) glow[group] = list = new List<Renderer>();
            list.AddRange(renderers.Where(r => r != null));
        }

        static Bounds BoundsOf(GameObject go)
        {
            Renderer[] all = go.GetComponentsInChildren<Renderer>();
            Bounds b = all[0].bounds;
            foreach (Renderer r in all) b.Encapsulate(r.bounds);
            return b;
        }

        static Transform Folder(string name, Transform parent = null)
        {
            var go = new GameObject(name);
            if (parent != null) go.transform.SetParent(parent, false);
            return go.transform;
        }

        // ------------------------------------------------------------------ scene

        static void BuildScene()
        {
            EnsureFolder("Assets/Scenes");
            UnityEngine.SceneManagement.Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            Transform world = Folder("World"), props = Folder("Props", world), lights = Folder("Lights", world);
            GameObject street = Spawn("Street", world), alley = Spawn("Alley", world);
            Dictionary<string, Transform> parts = Parts(street);
            foreach (KeyValuePair<string, Transform> p in Parts(alley)) if (!parts.ContainsKey(p.Key)) parts.Add(p.Key, p.Value);
            Renderer Find(string n) => parts.TryGetValue(n, out Transform t) ? t.GetComponent<Renderer>() : null;

            BuildColliders(Folder("Colliders", world));
            var gates = new Dictionary<string, SlidingGate>();
            BuildProps(props, gates);

            // What glows with which switch
            foreach (ShopDef s in layout.shops)
            {
                Glow(s.name, Find(s.name + "_Interior"), Find(s.name + "_Sign"), Find(s.name + "_Neon"));
                Glow(s.name + " Flats", Find(s.name + "_Upper"));
            }
            Glow("HotelNeon", Find("HotelNeon"));
            Glow("Mart", Find("Mart_Body"), Find("Mart_Sign"), Find("Mart_Tubes"));
            BuildLights(lights);
            BuildProbes(Folder("Reflections", world));

            var probes = Object.FindObjectsByType<ReflectionProbe>(FindObjectsInactive.Include);
            var shops = new List<Shopfront>();
            foreach (ShopDef s in layout.shops)
            {
                var go = new GameObject(s.name); go.transform.SetParent(Folder("Shop " + s.name.Replace("Shop", ""), world), false);
                go.transform.position = s.pos;
                var front = go.AddComponent<Shopfront>();
                front.closeAt = s.closeAt; front.startsClosed = s.closed;
                front.lights = Group(s.name); front.flats = Group(s.name + " Flats");
                front.shutter = s.shutter ? MakeShutter(go, n => Find($"{s.name}_Shutter_{n}")) : null;
                front.probe = probes.OrderBy(p => (p.transform.position - s.pos).sqrMagnitude).First();
                shops.Add(front);
            }
            var martDoor = Folder("Mart Shutter", world).gameObject;
            Shutter martShutter = MakeShutter(martDoor, n => Find("Mart_Shutter_" + n));

            // Blood
            GameObject stains = Spawn("Blood", world);
            var blood = stains.AddComponent<BloodTrail>();
            blood.lengths = Enumerable.Range(0, layout.bloodCount).Select(i => Part(stains, $"Blood_{i:00}")).ToArray();
            foreach (Renderer r in blood.lengths) r.shadowCastingMode = ShadowCastingMode.Off;

            PlayerRig player = BuildPlayer();
            LimpWoman woman = BuildWoman();
            StormSky storm = BuildSky();
            ScreenFx fx = BuildPost();
            Hud hud = BuildHud();
            BuildSound();

            // Rain
            var rain = Folder("Rain").gameObject.AddComponent<RainField>();
            rain.streaks = Effect("FX_Rain", "Rain"); rain.splashes = Effect("FX_RainSplash", "RainSplash");
            rain.player = player;
            rain.dry = new[]
            {
                new Bounds(new Vector3(60.5f, 1.6f, 111.6f), new Vector3(15f, 3.2f, 7.4f)),
                new Bounds(new Vector3(6.5f, 1.6f, 22f), new Vector3(5f, 3.2f, 72f)),
                new Bounds(new Vector3(-15f, 1.6f, 50f), new Vector3(5f, 3.2f, 128f))
            };
            rain.wetMaterials = palette.materials.Where(m => m.wet > 0f).Select(m => materials[m.name]).ToArray();
            rain.wetSurfaces = world.GetComponentsInChildren<Renderer>().Where(r => r.sharedMaterials.Any(m => rain.wetMaterials.Contains(m))).ToArray();
            rain.ripples = Enumerable.Range(0, 16).Select(i => Tex($"T_Ripple_{i:00}")).ToArray();

            // The night itself
            var director = Folder("Director").gameObject.AddComponent<GameDirector>();
            director.player = player; director.woman = woman; director.shops = shops.ToArray(); director.blood = blood; director.storm = storm;
            director.streetGate = gates["StreetGate"]; director.sideGate = gates["SideGate"]; director.sideGateLamp = Group("SideGate");
            director.mart = Group("Mart"); director.martShutter = martShutter; director.hud = hud; director.fx = fx;
            director.mouthLights = new[] { "Lamp3", "LampF3", "HotelNeon" }.Select(Group).ToArray();
            director.streetLights = new[] { "Lamp0", "Lamp1", "Lamp2", "Lamp4", "Lamp5", "LampF0", "LampF1", "LampF2", "LampF4", "Hazard" }.Select(Group)
                .Concat(shops.Select(s => s.lights)).ToArray();

            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene, ScenePath);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            AssetDatabase.SaveAssets();
        }

        static Shutter MakeShutter(GameObject on, Func<int, Renderer> slat)
        {
            var s = on.AddComponent<Shutter>();
            s.slats = Enumerable.Range(0, 10).Select(slat).Where(r => r != null).Select(r => r.transform).ToArray();
            if (s.slats.Length == 0) Debug.LogError("Hanging Woman: no shutter slats for " + on.name);
            return s;
        }

        static void BuildColliders(Transform parent)
        {
            foreach (ColliderDef c in layout.colliders)
            {
                var go = new GameObject(c.kind); go.transform.SetParent(parent, false);
                go.transform.position = c.center;
                go.AddComponent<BoxCollider>().size = c.size;
            }
        }

        static float MassOf(string model) => model == "TrashCan" ? 6f : model == "Crate" ? 9f : 1.4f;

        static void BuildProps(Transform parent, Dictionary<string, SlidingGate> gates)
        {
            int n = 0;
            foreach (PropDef p in layout.props)
            {
                GameObject go = Spawn(p.model, parent, $"{p.model} {n++}");
                go.transform.SetPositionAndRotation(p.pos, Quaternion.Euler(0f, p.yaw, 0f));
                switch (p.model)
                {
                    case "StreetLamp": Glow(p.group, Part(go, "StreetLampLens")); break;
                    case "WallLamp":
                        Renderer bulb = Part(go, "WallLampBulb");
                        bulb.shadowCastingMode = ShadowCastingMode.Off;
                        Glow(p.group, bulb);
                        break;
                    case "CarA": case "CarB": case "CarC":
                        if (p.group == "Hazard") { Renderer lamps = Part(go, p.model + "_Hazard"); lamps.sharedMaterial = HazardMaterial(); Glow("Hazard", lamps); }
                        break;
                    case "Gate":
                        bool toStreet = p.group == "StreetGate";
                        var gate = go.AddComponent<SlidingGate>();
                        gate.slide = toStreet ? new Vector3(0f, 0f, -3.5f) : new Vector3(-3.2f, 0f, 0f);
                        gate.startsOpen = toStreet;
                        Bounds b = BoundsOf(go);
                        var box = go.AddComponent<BoxCollider>();
                        box.center = go.transform.InverseTransformPoint(b.center); box.size = new Vector3(3.5f, b.size.y, 0.14f);
                        gates[p.group] = gate;
                        break;
                    case "TrashCan":
                        Renderer lid = Part(go, "TrashCanLid");
                        Transform lidRoot = Folder(go.name + " Lid", parent);
                        lidRoot.SetPositionAndRotation(go.transform.position + Vector3.up * 0.735f, go.transform.rotation);
                        lid.transform.SetParent(lidRoot, true);
                        lid.transform.position += Vector3.up * 0.735f;
                        if (p.dynamic) MakeLoose(lidRoot.gameObject, 0.9f, "can_", 0.7f, true);
                        break;
                }
                if (p.dynamic) MakeLoose(go, MassOf(p.model), p.model == "TrashCan" ? "can_" : "thud_", p.model == "TrashCan" ? 1f : 0.4f, p.model == "TrashCan");
            }
        }

        static void MakeLoose(GameObject go, float mass, string sound, float loudness, bool round)
        {
            if (round)
                foreach (MeshFilter f in go.GetComponentsInChildren<MeshFilter>())
                {
                    var hull = f.gameObject.AddComponent<MeshCollider>();
                    hull.convex = true; hull.sharedMesh = f.sharedMesh;
                }
            else
            {
                Quaternion turn = go.transform.rotation; go.transform.rotation = Quaternion.identity;
                Bounds b = BoundsOf(go);
                var box = go.AddComponent<BoxCollider>(); box.center = b.center - go.transform.position; box.size = b.size;
                go.transform.rotation = turn;
            }
            var rb = go.AddComponent<Rigidbody>();
            rb.mass = mass; rb.linearDamping = 0.15f; rb.angularDamping = 0.4f; rb.interpolation = RigidbodyInterpolation.Interpolate;
            var k = go.AddComponent<KnockAbout>(); k.sound = sound; k.loudness = loudness;
        }

        static Material HazardMaterial()
        {
            if (materials.TryGetValue("LampAmberLit", out Material m)) return m;
            m = SaveMaterial("LampAmberLit", FindShader("Universal Render Pipeline/Lit"));
            m.CopyPropertiesFromMaterial(materials["LampAmber"]);
            m.EnableKeyword("_EMISSION");
            m.SetColor("_EmissionColor", new Color(1f, 0.42f, 0.05f) * 7f);
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            EditorUtility.SetDirty(m);
            return materials["LampAmberLit"] = m;
        }

        // ------------------------------------------------------------------ light

        static readonly HashSet<string> shadowed = new HashSet<string> { "Lamp2", "Lamp3", "Lamp4", "LampF3", "HotelNeon", "AlleyBack" };

        static LightGroup Group(string name)
        {
            if (groups.TryGetValue(name, out LightGroup g)) return g;
            throw new Exception("Hanging Woman: no light group called " + name);
        }

        static void BuildLights(Transform parent)
        {
            var made = new Dictionary<string, List<Light>>();
            foreach (LightDef d in layout.lights)
            {
                var go = new GameObject(d.name); go.transform.SetParent(parent, false);
                go.transform.SetPositionAndRotation(d.pos, Quaternion.Euler(d.pitch, d.yaw, 0f));
                var l = go.AddComponent<Light>();
                l.type = d.kind == "spot" ? LightType.Spot : LightType.Point;
                l.color = d.color.gamma;                             // Light.color is authored in gamma space
                l.intensity = d.group == "SideGate" ? 11f : d.intensity;
                l.range = d.range;
                if (l.type == LightType.Spot) { l.spotAngle = d.angle; l.innerSpotAngle = d.angle * 0.35f; }
                l.lightmapBakeType = LightmapBakeType.Realtime;
                bool shade = d.shadows || shadowed.Contains(d.name);
                l.shadows = shade ? LightShadows.Soft : LightShadows.None;
                l.shadowNearPlane = 0.2f; l.shadowStrength = 1f;
                if (!made.TryGetValue(d.group, out List<Light> list)) made[d.group] = list = new List<Light>();
                list.Add(l);
            }
            foreach (string name in made.Keys.Union(glow.Keys).ToArray())
            {
                var go = new GameObject("Switch " + name); go.transform.SetParent(parent, false);
                var g = go.AddComponent<LightGroup>();
                if (made.TryGetValue(name, out List<Light> l)) { g.lights = l.ToArray(); go.transform.position = l[0].transform.position; foreach (Light x in l) x.transform.SetParent(go.transform, true); }
                if (glow.TryGetValue(name, out List<Renderer> r)) g.glow = r.ToArray();
                g.flicker = layout.flickers.Contains(name);
                if (name == "Hazard") go.AddComponent<Blinker>();
                groups[name] = g;
            }
        }

        static void BuildProbes(Transform parent)
        {
            void Probe(string name, Vector3 centre, Vector3 size)
            {
                var go = new GameObject("Probe " + name); go.transform.SetParent(parent, false);
                go.transform.position = new Vector3(centre.x, 1.9f, centre.z);
                var p = go.AddComponent<ReflectionProbe>();
                p.mode = ReflectionProbeMode.Realtime; p.refreshMode = ReflectionProbeRefreshMode.OnAwake; p.timeSlicingMode = ReflectionProbeTimeSlicingMode.IndividualFaces;
                p.resolution = 128; p.hdr = true; p.nearClipPlane = 0.1f; p.farClipPlane = 60f; p.boxProjection = true; p.blendDistance = 1.5f;
                p.center = centre - go.transform.position; p.size = size;
            }
            for (int i = 0; i < 6; i++) Probe("Street " + i, new Vector3(-4.2f, 6f, -4f + i * 20f), new Vector3(17.2f, 12.6f, 21f));
            Probe("A", new Vector3(17f, 6f, 59.7f), new Vector3(27f, 12.6f, 4f)); Probe("B", new Vector3(11.5f, 6f, 74f), new Vector3(3.8f, 12.6f, 27f));
            Probe("C", new Vector3(25f, 6f, 85.6f), new Vector3(27f, 12.6f, 4f)); Probe("D", new Vector3(38.5f, 6f, 75f), new Vector3(3.8f, 12.6f, 25f));
            Probe("E", new Vector3(49f, 6f, 64.4f), new Vector3(25f, 12.6f, 4f)); Probe("F", new Vector3(60.5f, 6f, 80f), new Vector3(3.8f, 12.6f, 33f));
            Probe("G", new Vector3(60.5f, 6f, 102f), new Vector3(15.4f, 12.6f, 12.2f)); Probe("Mart", new Vector3(60.5f, 1.6f, 111.5f), new Vector3(15f, 3.4f, 7.2f));
        }

        static StormSky BuildSky()
        {
            var go = new GameObject("Sky"); go.transform.rotation = Quaternion.Euler(64f, -28f, 0f);
            var l = go.AddComponent<Light>();
            l.type = LightType.Directional; l.color = new Color(0.78f, 0.86f, 1f); l.intensity = 0f; l.shadows = LightShadows.Soft; l.lightmapBakeType = LightmapBakeType.Realtime;
            var storm = go.AddComponent<StormSky>();
            storm.flash = l; storm.sky = Effect("FX_NightSky", "NightSky");

            RenderSettings.skybox = storm.sky; RenderSettings.sun = l;
            RenderSettings.ambientMode = AmbientMode.Flat; RenderSettings.ambientLight = storm.ambient.gamma;
            RenderSettings.fog = true; RenderSettings.fogMode = FogMode.ExponentialSquared; RenderSettings.fogDensity = 0.0165f; RenderSettings.fogColor = new Color(0.118f, 0.133f, 0.165f);
            RenderSettings.defaultReflectionMode = DefaultReflectionMode.Skybox; RenderSettings.reflectionIntensity = 1f;
            return storm;
        }

        // ------------------------------------------------------------------ people

        static PlayerRig BuildPlayer()
        {
            var root = new GameObject("Player") { tag = "Player" };
            root.transform.position = layout.playerStart;
            var body = root.AddComponent<CharacterController>();
            body.height = 1.76f; body.radius = 0.28f; body.center = new Vector3(0f, 0.9f, 0f); body.stepOffset = 0.3f; body.skinWidth = 0.025f; body.minMoveDistance = 0f;
            var rig = root.AddComponent<PlayerRig>();
            rig.head = Folder("Head", root.transform); rig.head.localPosition = new Vector3(0f, 1.62f, 0f);
            rig.bodyMount = Folder("Body Mount", root.transform); rig.bodyMount.localPosition = rig.head.localPosition;

            var eye = new GameObject("Camera") { tag = "MainCamera" }; eye.transform.SetParent(rig.head, false);
            var cam = eye.AddComponent<Camera>(); eye.AddComponent<AudioListener>();
            cam.fieldOfView = 62f; cam.nearClipPlane = 0.04f; cam.farClipPlane = 420f; cam.clearFlags = CameraClearFlags.Skybox; cam.allowHDR = true;
            UniversalAdditionalCameraData extra = cam.GetUniversalAdditionalCameraData();
            extra.renderPostProcessing = true; extra.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing; extra.antialiasingQuality = AntialiasingQuality.High; extra.renderShadows = true;
            rig.view = cam;

            GameObject phone = Spawn("FP_Phone", eye.transform), umbrella = Spawn("FP_Umbrella", rig.bodyMount), reach = Spawn("FP_Reach", eye.transform);
            foreach (GameObject g in new[] { phone, reach, umbrella })
                foreach (Renderer r in g.GetComponentsInChildren<Renderer>()) r.shadowCastingMode = g == umbrella && r.name == "Umbrella" ? ShadowCastingMode.On : ShadowCastingMode.Off;
            rig.phone = phone.transform; rig.umbrella = umbrella.transform; rig.reach = reach.transform;
            rig.phoneScreen = Part(phone, "PhoneScreen"); rig.phoneOverlay = Part(phone, "PhoneOverlay");
            rig.umbrellaHand = new[] { Part(umbrella, "UmbrellaHand"), Part(umbrella, "UmbrellaSleeve") };
            rig.torchScreen = Tex("T_Phone_Torch"); rig.endScreen = Tex("T_Phone_End");

            var glowGo = new GameObject("Screen Glow"); glowGo.transform.SetParent(phone.transform, false); glowGo.transform.localPosition = new Vector3(0f, 0.02f, -0.07f);
            rig.screenGlow = glowGo.AddComponent<Light>();
            rig.screenGlow.type = LightType.Point; rig.screenGlow.color = new Color(0.77f, 0.85f, 1f); rig.screenGlow.intensity = 0.035f; rig.screenGlow.range = 1.6f; rig.screenGlow.shadows = LightShadows.None;

            var torchGo = new GameObject("Torch"); torchGo.transform.SetParent(eye.transform, false);
            rig.torch = torchGo.AddComponent<Light>();
            rig.torch.type = LightType.Spot; rig.torch.color = new Color(0.97f, 0.985f, 1f); rig.torch.intensity = 9f; rig.torch.range = 26f; rig.torch.spotAngle = 62f; rig.torch.innerSpotAngle = 16f;
            rig.torch.shadows = LightShadows.Soft; rig.torch.shadowNearPlane = 0.25f; rig.torch.enabled = false;
            return rig;
        }

        static LimpWoman BuildWoman()
        {
            Transform root = Folder("Hanging Woman");
            var woman = root.gameObject.AddComponent<LimpWoman>();
            GameObject model = Spawn("HangingWoman", root, "Skeleton"), noose = Spawn("Noose", root);
            woman.rig = Load<TextAsset>(Data + "woman_rig.json");
            woman.skeleton = model.transform; woman.noose = noose.transform; woman.ropeMaterial = materials["Rope"]; woman.spot = layout.womanPos;
            woman.walls = layout.colliders.Where(c => c.kind == "wall" || c.kind == "prop").Select(c => new Bounds(c.center, c.size)).ToArray();
            foreach (SkinnedMeshRenderer r in model.GetComponentsInChildren<SkinnedMeshRenderer>()) { r.updateWhenOffscreen = true; r.quality = SkinQuality.Bone4; }

            // The simulation and the skeleton must agree on where every joint is.
            Dictionary<string, Transform> bones = Parts(model);
            float worst = 0f; string worstName = "";
            foreach (BoneDef b in JsonUtility.FromJson<RigData>(woman.rig.text).bones)
            {
                if (!bones.TryGetValue(b.name, out Transform t)) { Debug.LogError("Hanging Woman: the model has no bone called " + b.name); continue; }
                float miss = Vector3.Distance(t.position, b.head);
                if (miss > worst) { worst = miss; worstName = b.name; }
            }
            if (worst > 0.02f) Debug.LogWarning($"Hanging Woman: bone {worstName} is {worst * 100f:0} cm from where the simulation expects it.");
            return woman;
        }

        // ------------------------------------------------------------------ screen and sound

        static ScreenFx BuildPost()
        {
            AssetDatabase.DeleteAsset(ProfilePath);
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile, ProfilePath);
            T Add<T>() where T : VolumeComponent { T c = profile.Add<T>(false); c.name = typeof(T).Name; AssetDatabase.AddObjectToAsset(c, profile); return c; }

            Add<Tonemapping>().mode.Override(TonemappingMode.Neutral);
            var bloom = Add<Bloom>(); bloom.threshold.Override(0.95f); bloom.intensity.Override(0.55f); bloom.scatter.Override(0.68f); bloom.highQualityFiltering.Override(true);
            var colour = Add<ColorAdjustments>(); colour.postExposure.Override(0.1f); colour.contrast.Override(6f); colour.saturation.Override(-8f);
            var vignette = Add<Vignette>(); vignette.intensity.Override(0.3f); vignette.smoothness.Override(0.5f);
            Add<ChromaticAberration>().intensity.Override(0.06f);
            var grain = Add<FilmGrain>(); grain.type.Override(FilmGrainLookup.Medium1); grain.intensity.Override(0.25f); grain.response.Override(0.75f);
            Add<LensDistortion>().intensity.Override(0f);
            var blur = Add<MotionBlur>(); blur.intensity.Override(0.25f); blur.quality.Override(MotionBlurQuality.Medium);
            var ssr = Add<ScreenSpaceReflectionVolumeSettings>();    // the wet road
            ssr.mode.Override(ScreenSpaceReflectionVolumeSettings.ReflectionMode.OpaquesOnly);
            ssr.minimumSmoothness.Override(0.45f); ssr.smoothnessFadeStart.Override(0.65f); ssr.maxRayLength.Override(45f);
            EditorUtility.SetDirty(profile);

            var go = new GameObject("Post Processing");
            var volume = go.AddComponent<Volume>(); volume.isGlobal = true; volume.priority = 10f; volume.sharedProfile = profile;
            var fx = go.AddComponent<ScreenFx>(); fx.volume = volume;
            return fx;
        }

        static Hud BuildHud()
        {
            var hud = Folder("HUD").gameObject.AddComponent<Hud>();
            hud.display = Load<Font>(Fonts + "SpecialElite.ttf"); hud.plain = Load<Font>(Fonts + "Inter-Regular.ttf");
            return hud;
        }

        static void BuildSound()
        {
            var sound = Folder("Sound").gameObject.AddComponent<Sound>();
            sound.clips = AssetDatabase.FindAssets("t:AudioClip", new[] { Audio }).Select(AssetDatabase.GUIDToAssetPath).OrderBy(p => p).Select(AssetDatabase.LoadAssetAtPath<AudioClip>).ToArray();
            if (sound.clips.Length == 0) Debug.LogError("Hanging Woman: no audio clips in " + Audio);
        }
    }
}
