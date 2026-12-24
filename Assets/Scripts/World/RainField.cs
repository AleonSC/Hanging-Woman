using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace HangingWoman
{
    /// <summary>Builds the rain meshes once and tells their shaders where the lamps, torch, umbrella and roofs are.</summary>
    public class RainField : MonoBehaviour
    {
        public Material streaks, splashes;
        public int streakCount = 9000, splashCount = 1500;
        [Range(0, 1)] public float amount = 1f;
        [Tooltip("Places that stay dry.")] public Bounds[] dry = new Bounds[0];
        [Header("Rings on wet ground")]
        public Renderer[] wetSurfaces = new Renderer[0];
        public Material[] wetMaterials = new Material[0];
        public Texture2D[] ripples = new Texture2D[0];
        public float rippleRate = 15f;
        public PlayerRig player;

        const int Lamps = 16, Roofs = 3;
        static readonly int LampPos = Shader.PropertyToID("_HWLampPos"), LampColor = Shader.PropertyToID("_HWLampColor"), TorchPos = Shader.PropertyToID("_HWTorchPos"),
            TorchDir = Shader.PropertyToID("_HWTorchDir"), Umbrella = Shader.PropertyToID("_HWUmbrella"), RoofMin = Shader.PropertyToID("_HWRoofMin"), RoofMax = Shader.PropertyToID("_HWRoofMax"),
            RainTime = Shader.PropertyToID("_HWRainTime"), RainAmount = Shader.PropertyToID("_HWRainAmount"), DetailNormal = Shader.PropertyToID("_DetailNormalMap");

        readonly Vector4[] lampPos = new Vector4[Lamps], lampColor = new Vector4[Lamps], roofMin = new Vector4[Roofs], roofMax = new Vector4[Roofs];
        readonly List<Material> wet = new List<Material>();
        readonly List<Mesh> meshes = new List<Mesh>();
        readonly List<Light> nearby = new List<Light>();
        Light[] lights;
        Vector3 sortFrom;
        System.Comparison<Light> brighter;
        float nextSort;
        int frame = -1;

        void Start()
        {
            meshes.Add(Build("Rain Streaks", streaks, streakCount, true));
            meshes.Add(Build("Rain Splashes", splashes, splashCount, false));
            lights = FindObjectsByType<Light>(FindObjectsInactive.Include);
            brighter = (a, b) => Score(b).CompareTo(Score(a));
            for (int i = 0; i < Roofs; i++)
            {
                bool used = i < dry.Length;
                roofMin[i] = used ? dry[i].min : Vector3.one;        // min > max: never inside
                roofMax[i] = used ? dry[i].max : Vector3.zero;
            }
            foreach (Material source in wetMaterials)                // animate copies, never the assets
            {
                if (source == null) continue;
                var copy = new Material(source);
                foreach (Renderer r in wetSurfaces)
                {
                    Material[] list = r.sharedMaterials;
                    bool changed = false;
                    for (int i = 0; i < list.Length; i++) if (list[i] == source) { list[i] = copy; changed = true; }
                    if (changed) r.sharedMaterials = list;
                }
                wet.Add(copy);
            }
        }

        void OnDestroy()
        {
            foreach (Mesh m in meshes) if (m != null) Destroy(m);
            foreach (Material m in wet) if (m != null) Destroy(m);
        }

        Mesh Build(string label, Material material, int count, bool streak)
        {
            var random = new System.Random(label.Length);
            float R() => (float)random.NextDouble();
            var seed = new Vector3[count * 4]; var corner = new Vector2[count * 4]; var vary = new Vector2[count * 4]; var index = new int[count * 6];
            for (int i = 0; i < count; i++)
            {
                var s = new Vector3(R(), R(), R()); var v = new Vector2(R(), R());
                for (int k = 0; k < 4; k++)
                {
                    seed[i * 4 + k] = s; vary[i * 4 + k] = v;
                    corner[i * 4 + k] = new Vector2((k & 1) == 0 ? -1f : 1f, (k & 2) == 0 ? 0f : 1f);
                }
                int q = i * 6, b = i * 4;
                index[q] = b; index[q + 1] = b + 2; index[q + 2] = b + 1; index[q + 3] = b + 1; index[q + 4] = b + 2; index[q + 5] = b + 3;
            }
            var mesh = new Mesh { name = label, indexFormat = IndexFormat.UInt32, vertices = seed, uv = corner, uv2 = vary };
            mesh.triangles = index;
            mesh.bounds = new Bounds(Vector3.zero, Vector3.one * 2000f);  // placed by the shader, so never cull it
            mesh.UploadMeshData(true);
            var go = new GameObject(label);
            go.transform.SetParent(transform, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.AddComponent<MeshRenderer>();
            r.sharedMaterial = material; r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false;
            r.lightProbeUsage = LightProbeUsage.Off; r.reflectionProbeUsage = ReflectionProbeUsage.Off;
            return mesh;
        }

        float Score(Light l) => l.intensity / (4f + (l.transform.position - sortFrom).sqrMagnitude);

        void LateUpdate()
        {
            if (player == null || player.view == null) return;
            Vector3 eye = player.view.transform.position;
            if (Time.time >= nextSort)
            {
                nextSort = Time.time + 0.25f; sortFrom = eye;
                nearby.Clear();
                foreach (Light l in lights)
                    if (l != null && l != player.torch && l != player.screenGlow && l.type != LightType.Directional && l.isActiveAndEnabled && (l.transform.position - eye).sqrMagnitude < 40f * 40f) nearby.Add(l);
                nearby.Sort(brighter);
            }
            for (int i = 0; i < Lamps; i++)
            {
                if (i < nearby.Count && nearby[i] != null && nearby[i].enabled)
                {
                    Light l = nearby[i]; Vector3 p = l.transform.position; Color c = l.color.linear * l.intensity;
                    lampPos[i] = new Vector4(p.x, p.y, p.z, 1f / (l.range * l.range));
                    lampColor[i] = new Vector4(c.r, c.g, c.b, 0f);
                }
                else { lampPos[i] = new Vector4(0f, -1000f, 0f, 1f); lampColor[i] = Vector4.zero; }
            }
            Shader.SetGlobalVectorArray(LampPos, lampPos);
            Shader.SetGlobalVectorArray(LampColor, lampColor);
            Shader.SetGlobalVectorArray(RoofMin, roofMin);
            Shader.SetGlobalVectorArray(RoofMax, roofMax);
            Light torch = player.torch;
            Vector3 tp = torch.transform.position, td = torch.transform.forward;
            Shader.SetGlobalVector(TorchPos, new Vector4(tp.x, tp.y, tp.z, torch.enabled ? torch.intensity : 0f));
            Shader.SetGlobalVector(TorchDir, new Vector4(td.x, td.y, td.z, Mathf.Cos(torch.spotAngle * 0.5f * Mathf.Deg2Rad)));
            Shader.SetGlobalVector(Umbrella, player.Canopy);
            Shader.SetGlobalFloat(RainTime, Time.time);
            Shader.SetGlobalFloat(RainAmount, amount);

            if (ripples.Length == 0) return;
            int f = (int)(Time.time * rippleRate) % ripples.Length;
            if (f == frame) return;
            frame = f;
            foreach (Material m in wet) m.SetTexture(DetailNormal, ripples[f]);
        }
    }
}
