using System;
using System.Collections.Generic;
using UnityEngine;

namespace HangingWoman
{
    /// <summary>
    /// Verlet simulation of a dead weight on a rope. Nothing here is animated: the rope's pivot is moved and
    /// the body follows, hits things and flops. No engine calls beyond vector maths, so it also runs in Tests/LimpBodySim.
    /// Rest pose is the rig's bind pose in model space (feet at y = 0, facing -Z).
    /// </summary>
    public class LimpBody
    {
        public struct Box { public Vector3 min, max; }
        public struct Impact { public Vector3 point, normal; public float speed; public int particle; }
        public struct BonePose { public Vector3 position; public Quaternion delta; }

        enum Rule { Exact, AtLeast, AtMost }
        struct Link { public int a, b; public float rest, stiffness; public Rule rule; }

        public const int RopeSegments = 14;
        public const float Gravity = 9.81f;
        /// <summary>Height of the pivot above the ground when her toes just touch it. Short enough that she answers each yank.</summary>
        public const float PivotHeight = 4.6f;
        /// <summary>She is dead weight: anything moving up faster than this is damped, so swings stay near the ground.</summary>
        public float maxRise = 1.6f;

        public readonly List<Box> walls = new List<Box>();
        public readonly List<Impact> impacts = new List<Impact>();
        /// <summary>Kinematic top of the simulated rope. Move this to move her.</summary>
        public Vector3 pivot;
        public float groundFriction = 0.35f;
        public float airDrag = 0.8f;

        readonly RigData rig;
        readonly Dictionary<string, int> bone = new Dictionary<string, int>();
        readonly List<Link> links = new List<Link>();
        Vector3[] p, prev, rest;
        float[] w, radius;
        int count;
        float ropeLength;

        int hipL, hipR, spine, shL, shR, neck, headJ, headTop, headFront, knot;
        readonly int[] elbow = new int[2], wrist = new int[2], fingers = new int[2], knee = new int[2], ankle = new int[2], toe = new int[2];
        int hairStart, skirtStart, ropeStart, bodyCount;
        const int HairChains = 6, HairJoints = 4, SkirtChains = 6, SkirtJoints = 3;
        readonly List<Box> near = new List<Box>();

        Quaternion hipsRest, chestRest, headRest;
        Vector3 hipsOrigin, chestOrigin;

        public int BoneCount => rig.bones.Length;
        public Vector3 Knot => p[knot];
        public Vector3 Neck => p[neck];
        public Vector3 Chest => (p[shL] + p[shR]) * 0.5f;
        public Vector3 Hips => (p[hipL] + p[hipR]) * 0.5f;
        public Vector3 Head => (p[headTop] + p[headFront]) * 0.5f;
        public Vector3 Particle(int i) => p[i];
        public int ParticleCount => count;

        public LimpBody(RigData data)
        {
            rig = data;
            for (int i = 0; i < rig.bones.Length; i++) bone[rig.bones[i].name] = i;
            FindBones();
            Build();
        }

        class BoneIds { public int hips, spine, chest, neck, head; public int[][] limbs; public int[] hair, skirt; }
        BoneIds ids;
        static readonly string[] limbNames = { "UpperArm", "Forearm", "Hand", "Thigh", "Shin", "Foot" };
        void FindBones()
        {
            ids = new BoneIds { hips = bone["Hips"], spine = bone["Spine"], chest = bone["Chest"], neck = bone["Neck"], head = bone["Head"],
                limbs = new int[2][], hair = new int[HairChains * (HairJoints - 1)], skirt = new int[SkirtChains * (SkirtJoints - 1)] };
            for (int s = 0; s < 2; s++) ids.limbs[s] = Array.ConvertAll(limbNames, n => bone[n + (s == 0 ? "_L" : "_R")]);
            for (int c = 0; c < HairChains; c++) for (int k = 0; k < HairJoints - 1; k++) ids.hair[c * (HairJoints - 1) + k] = bone[$"Hair{c}_{k}"];
            for (int c = 0; c < SkirtChains; c++) for (int k = 0; k < SkirtJoints - 1; k++) ids.skirt[c * (SkirtJoints - 1) + k] = bone[$"Skirt{c}_{k}"];
        }

        Vector3 HeadOf(string n) => rig.bones[bone[n]].head;
        Vector3 TailOf(string n) => rig.bones[bone[n]].tail;

        void Build()
        {
            var pos = new List<Vector3>(); var mass = new List<float>(); var rad = new List<float>();
            int Add(Vector3 v, float m, float r) { pos.Add(v); mass.Add(m); rad.Add(r); return pos.Count - 1; }

            hipL = Add(HeadOf("Thigh_L"), 7f, 0.10f); hipR = Add(HeadOf("Thigh_R"), 7f, 0.10f);
            spine = Add(HeadOf("Spine"), 7f, 0.11f);
            shL = Add(HeadOf("UpperArm_L"), 5f, 0.07f); shR = Add(HeadOf("UpperArm_R"), 5f, 0.07f);
            neck = Add(HeadOf("Neck"), 3f, 0.06f);
            headJ = Add(HeadOf("Head"), 1.5f, 0.06f);
            headTop = Add(TailOf("Head"), 1.2f, 0.05f);
            headFront = Add(HeadOf("Head") + new Vector3(0, 0.095f, -0.095f), 2.4f, 0.05f);
            for (int s = 0; s < 2; s++)
            {
                string n = s == 0 ? "_L" : "_R";
                elbow[s] = Add(HeadOf("Forearm" + n), 1.6f, 0.045f);
                wrist[s] = Add(HeadOf("Hand" + n), 0.8f, 0.035f);
                fingers[s] = Add(TailOf("Hand" + n), 0.4f, 0.025f);
                knee[s] = Add(HeadOf("Shin" + n), 3.5f, 0.055f);
                ankle[s] = Add(HeadOf("Foot" + n), 1.4f, 0.04f);
                toe[s] = Add(TailOf("Foot" + n), 0.6f, 0.004f);
            }
            knot = Add(new Vector3(0, 1.765f, 0.104f), 1.0f, 0.04f);
            bodyCount = pos.Count;

            hairStart = pos.Count;
            for (int c = 0; c < HairChains; c++)
                for (int k = 0; k < HairJoints; k++)
                    Add(k < 3 ? HeadOf($"Hair{c}_{k}") : TailOf($"Hair{c}_2"), k == 0 ? 0f : 0.05f, 0.015f);
            skirtStart = pos.Count;
            for (int c = 0; c < SkirtChains; c++)
                for (int k = 0; k < SkirtJoints; k++)
                    Add(k < 2 ? HeadOf($"Skirt{c}_{k}") : TailOf($"Skirt{c}_1"), k == 0 ? 0f : 0.08f, 0.02f);

            ropeStart = pos.Count;                                   // ropeStart = pivot end, then down to the knot
            
            for (int i = 0; i < RopeSegments; i++)
                Add(Vector3.Lerp(new Vector3(0, PivotHeight, 0.104f), pos[knot], i / (float)RopeSegments), i == 0 ? 0f : 0.25f, 0.02f);

            count = pos.Count;
            rest = pos.ToArray(); radius = rad.ToArray();
            p = (Vector3[])rest.Clone(); prev = (Vector3[])rest.Clone();
            w = new float[count];
            for (int i = 0; i < count; i++) w[i] = mass[i] > 0 ? 1f / mass[i] : 0f;
            pivot = p[ropeStart];
            ropeLength = Vector3.Distance(rest[ropeStart], rest[knot]);

            void Full(params int[] ids) { for (int i = 0; i < ids.Length; i++) for (int j = i + 1; j < ids.Length; j++) Tie(ids[i], ids[j], 1f, Rule.Exact, 1f); }

            Full(hipL, hipR, spine);
            Full(shL, shR, neck, spine);
            Full(headJ, headTop, headFront);
            Tie(headJ, neck, 1f, Rule.Exact, 1f);
            foreach (int hip in new[] { hipL, hipR })                // a spine that folds, but not in half
            {
                Tie(hip, shL, 0.90f, Rule.AtLeast, 0.5f); Tie(hip, shR, 0.90f, Rule.AtLeast, 0.5f); Tie(hip, neck, 0.92f, Rule.AtLeast, 0.5f);
                Tie(hip, shL, 1.05f, Rule.AtMost, 0.5f); Tie(hip, shR, 1.05f, Rule.AtMost, 0.5f);
            }
            foreach (int sh in new[] { shL, shR })                   // broken-necked: lolls and twists, never spins
            {
                Tie(headTop, sh, 0.66f, Rule.AtLeast, 0.6f); Tie(headFront, sh, 0.74f, Rule.AtLeast, 0.6f); Tie(headFront, sh, 1.18f, Rule.AtMost, 0.4f);
            }
            Tie(headTop, spine, 0.955f, Rule.AtLeast, 0.6f);         // bows about 37 degrees, no further
            Tie(headFront, neck, 0.66f, Rule.AtLeast, 0.6f);
            Tie(headTop, neck, 0.80f, Rule.AtLeast, 0.6f);
            Tie(knot, neck, 1f, Rule.Exact, 1f);
            Tie(knot, headTop, 0.55f, Rule.AtLeast, 0.5f);
            Tie(knot, headJ, 0.85f, Rule.AtLeast, 0.5f); Tie(knot, headJ, 1.12f, Rule.AtMost, 0.5f);
            Tie(knot, shL, 0.86f, Rule.AtLeast, 0.3f); Tie(knot, shR, 0.86f, Rule.AtLeast, 0.3f);
            for (int s = 0; s < 2; s++)
            {
                int sh = s == 0 ? shL : shR, hip = s == 0 ? hipL : hipR;
                Tie(sh, elbow[s], 1f, Rule.Exact, 1f); Tie(elbow[s], wrist[s], 1f, Rule.Exact, 1f); Tie(wrist[s], fingers[s], 1f, Rule.Exact, 1f);
                Tie(sh, wrist[s], 0.42f, Rule.AtLeast, 0.6f); Tie(elbow[s], fingers[s], 0.72f, Rule.AtLeast, 0.6f);
                TieAbs(elbow[s], spine, 0.19f, Rule.AtLeast, 0.5f); TieAbs(wrist[s], hip, 0.15f, Rule.AtLeast, 0.5f); TieAbs(elbow[s], neck, 0.17f, Rule.AtLeast, 0.5f);
                Tie(hip, knee[s], 1f, Rule.Exact, 1f); Tie(knee[s], ankle[s], 1f, Rule.Exact, 1f); Tie(ankle[s], toe[s], 1f, Rule.Exact, 1f);
                Tie(hip, ankle[s], 0.50f, Rule.AtLeast, 0.6f); Tie(knee[s], toe[s], 0.84f, Rule.AtLeast, 0.7f); Tie(knee[s], toe[s], 1.03f, Rule.AtMost, 0.7f);
                Tie(spine, knee[s], 0.62f, Rule.AtLeast, 0.5f);
            }
            TieAbs(knee[0], knee[1], 0.115f, Rule.AtLeast, 0.7f); TieAbs(ankle[0], ankle[1], 0.095f, Rule.AtLeast, 0.7f); TieAbs(knee[0], knee[1], 0.62f, Rule.AtMost, 0.4f);
            for (int c = 0; c < HairChains; c++)
                for (int k = 0; k < HairJoints - 1; k++) Tie(hairStart + c * HairJoints + k, hairStart + c * HairJoints + k + 1, 1f, Rule.Exact, 1f);
            for (int c = 0; c < SkirtChains; c++)
            {
                for (int k = 0; k < SkirtJoints - 1; k++) Tie(skirtStart + c * SkirtJoints + k, skirtStart + c * SkirtJoints + k + 1, 1f, Rule.Exact, 1f);
                for (int k = 1; k < SkirtJoints; k++)                // cloth between neighbouring chains
                {
                    int a = skirtStart + c * SkirtJoints + k, b = skirtStart + SkirtNeighbour(c) * SkirtJoints + k;
                    Tie(a, b, 1.12f, Rule.AtMost, 0.4f); Tie(a, b, 0.45f, Rule.AtLeast, 0.2f);
                    foreach (int leg in k == 1 ? knee : ankle) TieAbs(a, leg, k == 1 ? 0.40f : 0.46f, Rule.AtMost, 0.5f);   // wet cloth stays with the legs
                }
            }
            for (int i = 0; i < RopeSegments; i++) Tie(ropeStart + i, i == RopeSegments - 1 ? knot : ropeStart + i + 1, 1f, Rule.Exact, 1f);

            hipsOrigin = (rest[hipL] + rest[hipR]) * 0.5f; chestOrigin = (rest[shL] + rest[shR]) * 0.5f;
            hipsRest = HipsFrame(rest); chestRest = ChestFrame(rest); headRest = HeadFrame(rest);
        }

        // woman.py lists the chains at azimuths -60, -120, 180, 0, 60, 120; this walks them round the body.
        static readonly int[] skirtRing = { 1, 0, 3, 4, 5, 2 };
        static int SkirtNeighbour(int c) { int i = Array.IndexOf(skirtRing, c); return skirtRing[(i + 1) % skirtRing.Length]; }

        void Tie(int a, int b, float scale, Rule rule, float stiffness) => links.Add(new Link { a = a, b = b, rest = Vector3.Distance(rest[a], rest[b]) * scale, rule = rule, stiffness = stiffness });
        void TieAbs(int a, int b, float dist, Rule rule, float stiffness) => links.Add(new Link { a = a, b = b, rest = dist, rule = rule, stiffness = stiffness });

        static Quaternion Frame(Vector3 right, Vector3 up)
        {
            Vector3 f = Vector3.Cross(right, up);
            if (f.sqrMagnitude < 1e-10f) f = Vector3.forward;
            return Quaternion.LookRotation(f.normalized, up.normalized);
        }
        Quaternion HipsFrame(Vector3[] q) => Frame(q[hipR] - q[hipL], q[spine] - (q[hipL] + q[hipR]) * 0.5f);
        Quaternion ChestFrame(Vector3[] q) => Frame(q[shR] - q[shL], q[neck] - q[spine]);
        Quaternion HeadFrame(Vector3[] q)
        {
            Vector3 up = q[headTop] - q[headJ], fwd = q[headFront] - q[headJ];
            return Frame(Vector3.Cross(up, fwd), up);
        }

        /// <summary>Put her at rest under a rope at this spot, yaw in degrees (0 = facing -Z).</summary>
        public void Place(Vector3 ground, float yaw)
        {
            Quaternion q = Quaternion.AngleAxis(yaw, Vector3.up);
            for (int i = 0; i < count; i++) p[i] = prev[i] = ground + q * rest[i];
            pivot = p[ropeStart];
            impacts.Clear();
        }

        /// <summary>h is the length of one substep (Step dt / substeps).</summary>
        public void AddVelocity(Vector3 v, float h) { for (int i = 0; i < bodyCount; i++) prev[i] -= v * h; }

        /// <summary>Turn the whole body about the rope without disturbing its motion.</summary>
        public void Spin(float degrees)
        {
            Quaternion q = Quaternion.AngleAxis(degrees, Vector3.up);
            Vector3 c = p[knot]; c.y = 0;
            for (int i = 0; i < ropeStart; i++) { p[i] = c + q * (p[i] - c); prev[i] = c + q * (prev[i] - c); }
        }

        /// <summary>A rope remembers which way it was laid. While twistHold is above zero it keeps turning her back to this yaw (same sense as Place).</summary>
        public float twistYaw, twistHold;

        /// <summary>Which way her chest faces: 0 = -Z, like Place.</summary>
        public float Yaw { get { Vector3 f = ChestFrame(p) * Quaternion.Inverse(chestRest) * Vector3.back; return Mathf.Atan2(-f.x, -f.z) * 57.29578f; } }

        void Untwist(float dt, float h)
        {
            float off = twistYaw - Yaw;
            off -= Mathf.Floor((off + 180f) / 360f) * 360f;
            Vector3 c = p[knot];
            float spin = 0f, inertia = 0f;
            for (int i = 0; i < bodyCount; i++)
            {
                Vector3 r = p[i] - c, v = (p[i] - prev[i]) / h;
                spin += (r.z * v.x - r.x * v.z) / w[i]; inertia += (r.x * r.x + r.z * r.z) / w[i];
            }
            float turn = (off / 57.29578f * twistHold - spin / inertia * 1.6f * Mathf.Sqrt(twistHold)) * dt;      // a damped torsion spring
            for (int i = 0; i < ropeStart; i++) { Vector3 r = p[i] - c; prev[i] -= new Vector3(r.z, 0, -r.x) * (turn * h); }
        }

        public void Step(float dt, int substeps = 4, int iterations = 10)
        {
            impacts.Clear();
            near.Clear();                                            // only the walls she could reach this step
            Vector3 c = Hips;
            for (int i = 0; i < walls.Count; i++)
                if (c.x > walls[i].min.x - 3f && c.x < walls[i].max.x + 3f && c.z > walls[i].min.z - 3f && c.z < walls[i].max.z + 3f) near.Add(walls[i]);
            float h = dt / substeps;
            if (twistHold > 0f) Untwist(dt, h);
            Vector3 from = p[ropeStart];
            for (int s = 1; s <= substeps; s++) Substep(h, iterations, Vector3.Lerp(from, pivot, s / (float)substeps));
        }

        void Substep(float h, int iterations, Vector3 pivotNow)
        {
            Vector3 g = new Vector3(0, -Gravity * h * h, 0);
            float drag = Mathf.Exp(-airDrag * h), clothDrag = Mathf.Exp(-3.5f * h), ropeDrag = Mathf.Exp(-1.5f * h);
            for (int i = 0; i < count; i++)
            {
                if (w[i] == 0f) continue;
                Vector3 v = (p[i] - prev[i]) * (i < bodyCount ? drag : i < ropeStart ? clothDrag : ropeDrag);
                float max = 14f * h;
                if (v.sqrMagnitude > max * max) v = v.normalized * max;
                if (i < ropeStart && v.y > maxRise * h) v.y = maxRise * h;
                prev[i] = p[i];
                p[i] += v + g;
            }
            prev[ropeStart] = p[ropeStart]; p[ropeStart] = pivotNow;

            for (int it = 0; it < iterations; it++)
            {
                PinRoots();
                for (int i = 0; i < links.Count; i++) Solve(links[i]);
                Knees();
                Vector3 d = p[knot] - p[ropeStart];                  // the rope never stretches, however light its links
                float len = d.magnitude;
                if (len > ropeLength) p[knot] = p[ropeStart] + d * (ropeLength / len);
                Cloth();
                Collide(it == iterations - 1, h);
            }
        }

        void Solve(in Link l)
        {
            Vector3 d = p[l.b] - p[l.a];
            float len = d.magnitude;
            if (len < 1e-6f) return;
            if (l.rule == Rule.AtLeast && len >= l.rest) return;
            if (l.rule == Rule.AtMost && len <= l.rest) return;
            float ws = w[l.a] + w[l.b];
            if (ws == 0f) return;
            Vector3 c = d * ((len - l.rest) / len * l.stiffness / ws);
            p[l.a] += c * w[l.a]; p[l.b] -= c * w[l.b];
        }

        void PinRoots()
        {
            Quaternion hd = HeadFrame(p) * Quaternion.Inverse(headRest), hp = HipsFrame(p) * Quaternion.Inverse(hipsRest);
            Vector3 hc = (p[hipL] + p[hipR]) * 0.5f;
            for (int c = 0; c < HairChains; c++) { int i = hairStart + c * HairJoints; prev[i] = p[i]; p[i] = p[headJ] + hd * (rest[i] - rest[headJ]); }
            for (int c = 0; c < SkirtChains; c++) { int i = skirtStart + c * SkirtJoints; prev[i] = p[i]; p[i] = hc + hp * (rest[i] - hipsOrigin); }
        }

        void Knees()                                                 // knees may only fold backwards
        {
            Vector3 back = HipsFrame(p) * Quaternion.Inverse(hipsRest) * Vector3.forward;
            for (int s = 0; s < 2; s++)
            {
                int hip = s == 0 ? hipL : hipR;
                Vector3 mid = (p[hip] + p[ankle[s]]) * 0.5f;
                float ahead = Vector3.Dot(p[knee[s]] - mid, back);
                if (ahead > 0.01f)
                {
                    Vector3 c = back * ((ahead - 0.01f) * 0.35f);
                    p[knee[s]] -= c; p[hip] += c * 0.25f; p[ankle[s]] += c * 0.5f;
                }
            }
        }

        void PushOut(int i, Vector3 c, float r)
        {
            Vector3 d = p[i] - c;
            float m = d.sqrMagnitude;
            if (m >= r * r || m < 1e-10f) return;
            p[i] = c + d * (r / Mathf.Sqrt(m));
        }

        void Cloth()
        {
            Vector3 chest = (p[shL] + p[shR]) * 0.5f, back = ChestFrame(p) * Quaternion.Inverse(chestRest) * Vector3.forward, up = (p[neck] - p[spine]).normalized;
            for (int c = 0; c < HairChains; c++)
                for (int k = 1; k < HairJoints; k++)
                {
                    int side = c >= 4 ? 1 : c <= 1 ? -1 : 0;         // chains 4-5 grow at the back, 0-1 at the front
                    if (side != 0)
                    {
                        Vector3 rel = p[hairStart + c * HairJoints + k] - chest;
                        float high = Vector3.Dot(rel, up), need = side > 0 ? 0.168f - Mathf.Max(0f, high - 0.04f) * 0.45f : 0.132f;   // outside the dress, not under it
                        float off = need - side * Vector3.Dot(rel, back);
                        if (off > 0 && high < (side > 0 ? 0.26f : 0.02f)) p[hairStart + c * HairJoints + k] += back * (side * off * 0.6f);
                    }
                    int i = hairStart + c * HairJoints + k;
                    PushOut(i, chest, 0.135f); PushOut(i, p[spine], 0.13f); PushOut(i, p[neck], 0.075f); PushOut(i, p[shL], 0.07f); PushOut(i, p[shR], 0.07f);
                }
            for (int c = 0; c < SkirtChains; c++)
                for (int k = 1; k < SkirtJoints; k++)
                {
                    int i = skirtStart + c * SkirtJoints + k;
                    for (int s = 0; s < 2; s++)
                    {
                        Vector3 hip = p[s == 0 ? hipL : hipR];
                        PushOut(i, p[knee[s]], 0.10f); PushOut(i, (hip + p[knee[s]]) * 0.5f, 0.12f); PushOut(i, (p[knee[s]] + p[ankle[s]]) * 0.5f, 0.09f);
                    }
                }
        }

        void Collide(bool last, float h)
        {
            for (int i = 0; i < ropeStart; i++)
            {
                if (w[i] == 0f) continue;
                float r = radius[i];
                if (p[i].y < r)
                {
                    float speed = (prev[i].y - p[i].y) / h;
                    p[i].y = r;
                    if (last)
                    {
                        Vector3 v = p[i] - prev[i]; v.y = 0;
                        prev[i] += v * (i < bodyCount ? groundFriction * 0.12f : 0.05f);
                        if (prev[i].y < p[i].y) prev[i].y = p[i].y;
                        if (i < bodyCount && speed > 1.2f) impacts.Add(new Impact { point = p[i], normal = Vector3.up, speed = speed, particle = i });
                    }
                }
                for (int b = 0; b < near.Count; b++)
                {
                    Vector3 lo = near[b].min, hi = near[b].max;
                    float x0 = p[i].x - (lo.x - r), x1 = hi.x + r - p[i].x, z0 = p[i].z - (lo.z - r), z1 = hi.z + r - p[i].z, y1 = hi.y + r - p[i].y;
                    if (x0 <= 0 || x1 <= 0 || z0 <= 0 || z1 <= 0 || y1 <= 0 || p[i].y < lo.y - r) continue;
                    float m = Mathf.Min(Mathf.Min(x0, x1), Mathf.Min(Mathf.Min(z0, z1), y1));
                    Vector3 n = m == x0 ? Vector3.left : m == x1 ? Vector3.right : m == z0 ? Vector3.back : m == z1 ? Vector3.forward : Vector3.up;
                    Vector3 v = p[i] - prev[i];
                    float into = -Vector3.Dot(v, n) / h;
                    p[i] += n * m;
                    if (i < bodyCount)
                    {
                        if (into > 0.9f) impacts.Add(new Impact { point = p[i], normal = n, speed = into, particle = i });
                        Vector3 t = v - n * Vector3.Dot(v, n);
                        prev[i] = p[i] - t * 0.97f - n * Mathf.Max(0, into * h * 0.12f);
                    }
                }
            }
        }

        /// <summary>World pose for every bone: position of its joint, and the rotation away from its bind pose.</summary>
        public void Solve(BonePose[] pose)
        {
            Quaternion hips = HipsFrame(p) * Quaternion.Inverse(hipsRest), chest = ChestFrame(p) * Quaternion.Inverse(chestRest), head = HeadFrame(p) * Quaternion.Inverse(headRest);
            Vector3 hc = Hips, cc = Chest;
            void Set(int b, Vector3 pos, Quaternion q) => pose[b] = new BonePose { position = pos, delta = q };
            Quaternion Aim(Quaternion parent, Vector3 restDir, Vector3 dir)
            {
                Vector3 now = parent * restDir;
                return (dir.sqrMagnitude < 1e-10f ? Quaternion.identity : Quaternion.FromToRotation(now, dir)) * parent;
            }
            Set(ids.hips, hc + hips * (rig.bones[ids.hips].head - hipsOrigin), hips);
            Set(ids.spine, p[spine], Quaternion.Slerp(hips, chest, 0.5f));
            Set(ids.chest, cc + chest * (rig.bones[ids.chest].head - chestOrigin), chest);
            Set(ids.neck, p[neck], Aim(Quaternion.Slerp(chest, head, 0.5f), rest[headJ] - rest[neck], p[headJ] - p[neck]));
            Set(ids.head, p[headJ], head);
            for (int s = 0; s < 2; s++)
            {
                int[] n = ids.limbs[s];
                int sh = s == 0 ? shL : shR, hip = s == 0 ? hipL : hipR;
                Quaternion a = Aim(chest, rest[elbow[s]] - rest[sh], p[elbow[s]] - p[sh]); Set(n[0], p[sh], a);
                Quaternion f = Aim(a, rest[wrist[s]] - rest[elbow[s]], p[wrist[s]] - p[elbow[s]]); Set(n[1], p[elbow[s]], f);
                Set(n[2], p[wrist[s]], Aim(f, rest[fingers[s]] - rest[wrist[s]], p[fingers[s]] - p[wrist[s]]));
                Quaternion t = Aim(hips, rest[knee[s]] - rest[hip], p[knee[s]] - p[hip]); Set(n[3], p[hip], t);
                Quaternion c = Aim(t, rest[ankle[s]] - rest[knee[s]], p[ankle[s]] - p[knee[s]]); Set(n[4], p[knee[s]], c);
                Set(n[5], p[ankle[s]], Aim(c, rest[toe[s]] - rest[ankle[s]], p[toe[s]] - p[ankle[s]]));
            }
            for (int c = 0; c < HairChains; c++)
            {
                Quaternion q = head;
                for (int k = 0; k < HairJoints - 1; k++) { int i = hairStart + c * HairJoints + k; q = Aim(q, rest[i + 1] - rest[i], p[i + 1] - p[i]); Set(ids.hair[c * (HairJoints - 1) + k], p[i], q); }
            }
            for (int c = 0; c < SkirtChains; c++)
            {
                Quaternion q = hips;
                for (int k = 0; k < SkirtJoints - 1; k++) { int i = skirtStart + c * SkirtJoints + k; q = Aim(q, rest[i + 1] - rest[i], p[i + 1] - p[i]); Set(ids.skirt[c * (SkirtJoints - 1) + k], p[i], q); }
            }
        }

        /// <summary>Rope points from the knot up to the pivot, then on into the sky.</summary>
        public int RopePoints(Vector3[] into, float skyHeight)
        {
            int n = 0;
            into[n++] = p[knot];
            for (int i = RopeSegments - 1; i >= 0; i--) into[n++] = p[ropeStart + i];
            Vector3 top = p[ropeStart], dir = (p[ropeStart] - p[ropeStart + 1]).normalized;
            int extra = into.Length - n;
            for (int i = 1; i <= extra; i++)
            {
                float t = i / (float)extra, y = (skyHeight - top.y) * t * t;
                float lean = 10f * (1f - Mathf.Exp(-y / 10f));       // the lean dies out: overhead it is simply vertical
                into[n++] = new Vector3(top.x + dir.x * lean, top.y + y, top.z + dir.z * lean);
            }
            return n;
        }

        /// <summary>Largest relative stretch in any rigid link; used by the tests.</summary>
        public float WorstStretch()
        {
            float worst = 0;
            foreach (var l in links)
                if (l.rule == Rule.Exact && l.a < bodyCount && l.b < bodyCount) worst = Mathf.Max(worst, Mathf.Abs(Vector3.Distance(p[l.a], p[l.b]) / l.rest - 1f));
            return worst;
        }
    }
}
