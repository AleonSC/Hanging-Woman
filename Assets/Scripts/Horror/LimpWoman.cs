using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using Random = UnityEngine.Random;

namespace HangingWoman
{
    /// <summary>
    /// Puts the limp-body simulation on screen: skeleton, noose, the endless rope, sounds and the colliders that
    /// knock bins about. She has no animations. The rope moves; she is dragged after it.
    /// </summary>
    [DefaultExecutionOrder(-10)]
    public class LimpWoman : MonoBehaviour
    {
        public enum State { Hanging, Dragged, Chasing, Held }

        public TextAsset rig;
        [Tooltip("Imported model, standing at the origin in its bind pose.")] public Transform skeleton;
        [Tooltip("The knot. The loop round her neck is part of her own mesh.")] public Transform noose;
        public Material ropeMaterial;
        public Vector3 spot = new Vector3(21f, 0f, 59.7f);
        public Bounds[] walls = new Bounds[0];
        public float ropeRadius = 0.0145f, ropeTop = 380f;

        /// <summary>Raised on every hard hit: speed in m/s, and where.</summary>
        public event Action<float, Vector3> Slammed;

        public State Now { get; private set; }
        public Vector3 Neck { get; private set; }
        public Vector3 Chest { get; private set; }
        public Vector3 Head { get; private set; }
        public Vector3 Knot { get; private set; }
        public float RopeGap => chase != null ? chase.Gap : 99f;

        /// <summary>How far up the knot model the standing rope leaves it: ROPE_EXIT in Blender/scripts/common.py.</summary>
        const float RopeExit = 0.150f;
        const float TwistHold = 5f;                                  // how firmly the rope keeps her facing one way while she hangs

        LimpBody body;
        RopeChase chase;
        Transform[] bones;
        Quaternion[] restRotation;
        LimpBody.BonePose[] before, after;
        Vector3[] ropeBefore, ropeAfter, ropeNow;
        int ropeCount, neckBone;
        Vector3 home, heldPivot, knotSeat;                           // knotSeat: neck joint to knot, in the bind pose
        float heldSpeed, facing, clock, dragClock, nextThud, nextCreak;
        Transform prey;
        Rigidbody[] pushers;
        AudioSource ropeLoop, dragLoop;

        Mesh ropeMesh;
        Vector3[] tubeV, tubeN;
        const int Sides = 9;

        void Awake()
        {
            var data = JsonUtility.FromJson<RigData>(rig.text);
            body = new LimpBody(data);
            foreach (Bounds b in walls) body.walls.Add(new LimpBody.Box { min = b.min, max = b.max });

            var found = new Dictionary<string, Transform>();
            foreach (Transform t in skeleton.GetComponentsInChildren<Transform>(true)) if (!found.ContainsKey(t.name)) found.Add(t.name, t);
            bones = new Transform[data.bones.Length]; restRotation = new Quaternion[data.bones.Length];
            for (int i = 0; i < bones.Length; i++)
            {
                if (!found.TryGetValue(data.bones[i].name, out bones[i])) { Debug.LogError("Rig has no bone called " + data.bones[i].name, this); continue; }
                restRotation[i] = bones[i].rotation;                 // skeleton root is unrotated, so this is model space
                if (data.bones[i].name == "Neck") { neckBone = i; knotSeat = data.knot - data.bones[i].head; }
            }
            foreach (SkinnedMeshRenderer r in skeleton.GetComponentsInChildren<SkinnedMeshRenderer>()) r.updateWhenOffscreen = true;

            before = new LimpBody.BonePose[bones.Length]; after = new LimpBody.BonePose[bones.Length];
            ropeBefore = new Vector3[48]; ropeAfter = new Vector3[48]; ropeNow = new Vector3[48];
            BuildRope();
            BuildPushers();
            Place(spot, false);
        }

        void Start()
        {
            ropeLoop = Sound.Loop("rope_loop", noose, 0f, 16f);
            dragLoop = Sound.Loop("drag_loop", pushers[1].transform, 0f, 20f);
            nextCreak = Time.time + 2f;
        }

        void OnDestroy() { if (ropeMesh != null) Destroy(ropeMesh); }

        // ------------------------------------------------------------------ orders from the director

        /// <summary>Hang her here, with her back to the street or facing it.</summary>
        public void Place(Vector3 ground, bool facingStreet)
        {
            facing = facingStreet ? 90f : -90f;
            body.Place(ground, facing);
            body.twistYaw = facing; body.twistHold = TwistHold;
            home = body.pivot;
            Now = State.Hanging;
            for (int i = 0; i < 60; i++) body.Step(1f / 60f);        // let her settle on the rope
            Capture(); Capture();
        }

        /// <summary>Turn her round. Only ever done while nobody is looking.</summary>
        public void TurnRound() { facing += 180f; body.Spin(180f); Capture(); Capture(); }

        public void BeginDrag() { Now = State.Dragged; dragClock = 0f; }

        public void BeginChase(Transform player, float warmup)
        {
            prey = player;
            chase = new RopeChase(body.walls);
            chase.Begin(body.pivot, player.position, warmup);
            Now = State.Chasing;
        }

        /// <summary>Take the rope somewhere by hand.</summary>
        public void Haul(Vector3 pivot, float speed) { Now = State.Held; heldPivot = pivot; heldSpeed = speed; }

        public void AddWall(Bounds b) => body.walls.Add(new LimpBody.Box { min = b.min, max = b.max });

        public void Kick(Vector3 velocity) => body.AddVelocity(velocity, Time.fixedDeltaTime / 4f);

        // ------------------------------------------------------------------ simulation

        void FixedUpdate()
        {
            float dt = Time.fixedDeltaTime;
            clock += dt;
            body.twistHold = Now == State.Hanging ? TwistHold : 0f;  // once she is dragged, nothing holds her straight
            switch (Now)
            {
                case State.Hanging:                                  // barely moving in the wind
                    body.pivot = home + new Vector3(Mathf.Sin(clock * 0.9f) * 0.02f, 0f, Mathf.Sin(clock * 0.7f) * 0.035f);
                    body.twistYaw = facing + Mathf.Sin(clock * 0.43f) * 9f;
                    break;
                case State.Dragged:
                    dragClock += dt;
                    body.pivot = home + RevealDrag.Offset(dragClock);
                    break;
                case State.Chasing:
                    body.pivot = chase.Step(prey.position, dt);
                    if (chase.Kick.sqrMagnitude > 0f) body.AddVelocity(chase.Kick, dt / 4f);
                    break;
                case State.Held:
                    body.pivot = Vector3.MoveTowards(body.pivot, heldPivot, heldSpeed * dt);
                    break;
            }
            body.Step(dt);
            Capture();
            MovePushers();
            Hear(dt);
        }

        void Capture()
        {
            (before, after) = (after, before);
            (ropeBefore, ropeAfter) = (ropeAfter, ropeBefore);
            body.Solve(after);
            ropeCount = body.RopePoints(ropeAfter, ropeTop);
        }

        void LateUpdate()
        {
            float u = Mathf.Clamp01((Time.time - Time.fixedTime) / Time.fixedDeltaTime);
            for (int i = 0; i < bones.Length; i++)
            {
                if (bones[i] == null) continue;
                bones[i].SetPositionAndRotation(Vector3.Lerp(before[i].position, after[i].position, u), Quaternion.Slerp(before[i].delta, after[i].delta, u) * restRotation[i]);
            }
            for (int i = 0; i < ropeCount; i++) ropeNow[i] = Vector3.Lerp(ropeBefore[i], ropeAfter[i], u);
            SeatNoose(u);
            Neck = Vector3.Lerp(Neck, body.Neck, 0.6f); Chest = body.Chest; Head = body.Head; Knot = ropeNow[0];
            DrawRope();
        }

        /// <summary>
        /// The loop is skinned to her neck, so it always fits. The knot sits where the two sides of the loop meet behind
        /// her neck and leans the way the rope pulls; the rope is then eased over so that it leaves the top of the knot.
        /// </summary>
        void SeatNoose(float u)
        {
            Quaternion neck = Quaternion.Slerp(before[neckBone].delta, after[neckBone].delta, u);
            Vector3 seat = Vector3.Lerp(before[neckBone].position, after[neckBone].position, u) + neck * knotSeat;
            Vector3 pull = ((ropeNow[0] - seat).normalized + (ropeNow[1] - seat).normalized).normalized, rest = neck * Vector3.up;
            pull = Vector3.RotateTowards(rest, pull, 75f * Mathf.Deg2Rad, 0f);
            noose.SetPositionAndRotation(seat, Quaternion.FromToRotation(rest, pull) * neck);

            Vector3 shift = seat + pull * RopeExit - ropeNow[0], last = ropeNow[0];
            float along = 0f;
            for (int i = 0; i < ropeCount; i++)
            {
                along += Vector3.Distance(ropeNow[i], last); last = ropeNow[i];
                ropeNow[i] += shift * Mathf.Clamp01(1f - along / 2.5f);
            }
        }

        // ------------------------------------------------------------------ rope mesh

        void BuildRope()
        {
            int rings = ropeNow.Length;
            tubeV = new Vector3[rings * (Sides + 1)]; tubeN = new Vector3[tubeV.Length];
            var uv = new Vector2[tubeV.Length]; var tri = new int[(rings - 1) * Sides * 6];
            for (int r = 0; r < rings; r++) for (int s = 0; s <= Sides; s++) uv[r * (Sides + 1) + s] = new Vector2(s / (float)Sides, r);
            for (int r = 0, q = 0; r < rings - 1; r++)
                for (int s = 0; s < Sides; s++)
                {
                    int a = r * (Sides + 1) + s, b = a + Sides + 1;
                    tri[q++] = a; tri[q++] = b; tri[q++] = a + 1; tri[q++] = a + 1; tri[q++] = b; tri[q++] = b + 1;
                }
            ropeMesh = new Mesh { name = "Endless Rope" };
            ropeMesh.MarkDynamic();
            ropeMesh.vertices = tubeV; ropeMesh.uv = uv; ropeMesh.triangles = tri;
            ropeMesh.bounds = new Bounds(Vector3.zero, Vector3.one * 2000f);
            ropeUv = uv;
            var go = new GameObject("Endless Rope");
            go.transform.SetParent(transform.parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = ropeMesh;
            var look = go.AddComponent<MeshRenderer>();
            look.sharedMaterial = ropeMaterial; look.shadowCastingMode = ShadowCastingMode.TwoSided;
        }

        Vector2[] ropeUv;

        void DrawRope()
        {
            Vector3 eye = Camera.main != null ? Camera.main.transform.position : Vector3.zero;
            float along = 0f;
            Vector3 side = Vector3.right;
            for (int r = 0; r < ropeNow.Length; r++)
            {
                int i = Mathf.Min(r, ropeCount - 1);                 // spare rings collapse onto the last point
                Vector3 p = ropeNow[i];
                Vector3 up = (ropeNow[Mathf.Min(i + 1, ropeCount - 1)] - ropeNow[Mathf.Max(i - 1, 0)]).normalized;
                side = Vector3.ProjectOnPlane(side, up).normalized;
                Vector3 across = Vector3.Cross(up, side);
                if (i > 0 && r == i) along += Vector3.Distance(p, ropeNow[i - 1]);
                float radius = Mathf.Max(ropeRadius, Vector3.Distance(eye, p) * 0.00085f);  // never thinner than a pixel, so it never seems to end
                for (int s = 0; s <= Sides; s++)
                {
                    float a = s * Mathf.PI * 2f / Sides;
                    Vector3 n = side * Mathf.Cos(a) + across * Mathf.Sin(a);
                    int k = r * (Sides + 1) + s;
                    tubeN[k] = n; tubeV[k] = p + n * radius;
                    ropeUv[k].y = along / (Mathf.PI * 2f * ropeRadius);
                }
            }
            ropeMesh.vertices = tubeV; ropeMesh.normals = tubeN; ropeMesh.uv = ropeUv;
        }

        // ------------------------------------------------------------------ touching the world

        void BuildPushers()
        {
            float[] radius = { 0.16f, 0.24f, 0.21f, 0.18f };
            pushers = new Rigidbody[radius.Length];
            for (int i = 0; i < radius.Length; i++)
            {
                var go = new GameObject("Pusher " + i);
                go.transform.SetParent(transform, false);
                go.transform.position = spot + Vector3.up * 1.2f;
                go.AddComponent<SphereCollider>().radius = radius[i];
                pushers[i] = go.AddComponent<Rigidbody>();
                pushers[i].isKinematic = true;
            }
        }

        public void IgnoreCollisionsWith(Collider other)
        {
            foreach (Rigidbody p in pushers) Physics.IgnoreCollision(p.GetComponent<Collider>(), other);
        }

        void MovePushers()
        {
            Vector3 hips = body.Hips;
            pushers[0].MovePosition(body.Head);
            pushers[1].MovePosition(body.Chest);
            pushers[2].MovePosition(hips);
            pushers[3].MovePosition(new Vector3(hips.x, 0.42f, hips.z));
        }

        void Hear(float dt)
        {
            float worst = 0f; Vector3 at = Vector3.zero;
            foreach (LimpBody.Impact hit in body.impacts)
                if (hit.normal.y < 0.5f && hit.speed > worst) { worst = hit.speed; at = hit.point; }
            if (worst > 1.5f && clock > nextThud)
            {
                nextThud = clock + 0.16f;
                Sound.At("thud_", at, Mathf.Clamp(worst / 4.5f, 0.3f, 1f), Random.Range(0.9f, 1.08f), 34f);
                Slammed?.Invoke(worst, at);
            }
            bool moving = Now == State.Dragged || Now == State.Chasing;
            if (ropeLoop != null) ropeLoop.volume = Mathf.MoveTowards(ropeLoop.volume, moving ? 0.8f : 0.28f, dt * 1.5f);
            if (dragLoop != null) dragLoop.volume = Mathf.MoveTowards(dragLoop.volume, moving ? 0.7f : 0f, dt * 2f);
            if (Time.time > nextCreak)
            {
                nextCreak = Time.time + (moving ? Random.Range(0.8f, 1.7f) : Random.Range(4f, 8f));
                Sound.At("creak_", Knot, moving ? 0.8f : 0.4f, Random.Range(0.85f, 1.1f), 24f);
            }
        }
    }
}
