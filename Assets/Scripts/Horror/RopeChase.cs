using System.Collections.Generic;
using UnityEngine;

namespace HangingWoman
{
    /// <summary>Drives the rope's pivot along the player's own footsteps, yanking and swaying so the body it leads hits things.</summary>
    public class RopeChase
    {
        public float minSpeed = 4.75f, maxSpeed = 7f, sway = 1.05f, height = LimpBody.PivotHeight - 0.02f;
        /// <summary>How long the rope hangs still, letting the player gather themselves, unless they bolt first.</summary>
        public float patience = 2.4f;
        /// <summary>Path distance left between the rope and the player.</summary>
        public float Gap { get; private set; }
        public Vector3 Position { get; private set; }
        public float Speed { get; private set; }
        public float Yank { get; private set; }
        /// <summary>Sideways kick to give the body this step (m/s); zero except on the beat of each yank.</summary>
        public Vector3 Kick { get; private set; }

        readonly List<Vector3> crumbs = new List<Vector3>();
        readonly List<LimpBody.Box> walls;
        Vector3 onPath;
        int next;
        float time, warmup;
        bool going;
        uint seed = 7;

        public RopeChase(List<LimpBody.Box> walls) { this.walls = walls; }

        float Rand() { seed ^= seed << 13; seed ^= seed >> 17; seed ^= seed << 5; return (seed & 0xFFFFFF) / (float)0x1000000; }
        static Vector3 Flat(Vector3 v) => new Vector3(v.x, 0, v.z);

        public void Begin(Vector3 pivot, Vector3 player, float warmupSeconds)
        {
            crumbs.Clear(); next = 0; time = 0; going = false; warmup = Mathf.Max(0.01f, warmupSeconds);
            onPath = Flat(pivot); crumbs.Add(Flat(player));
            Position = pivot; phase = 0; side = Rand() < 0.5f ? -1 : 1; swayNow = 0;
            Gap = Vector3.Distance(onPath, Flat(player));
        }

        float phase, swayNow, swayTarget, kick;
        int side = 1;

        public Vector3 Step(Vector3 player, float dt)
        {
            time += dt;
            player = Flat(player);
            if (Vector3.Distance(crumbs[crumbs.Count - 1], player) > 0.35f) crumbs.Add(player);

            Gap = Remaining(player);
            Kick = Vector3.zero;
            if (!going)
            {
                if (time < patience && Vector3.Distance(crumbs[0], player) < 0.7f) return Position;
                going = true; time = 0f;
            }
            float want = Mathf.Lerp(minSpeed, maxSpeed, Mathf.Clamp01((Gap - 2.5f) / 9f)) * Mathf.SmoothStep(0.1f, 1f, time / warmup);
            phase += dt / 1.15f;                                     // one yank every 1.15 s
            if (phase >= 1f)
            {
                phase -= 1f; side = -side;
                swayTarget = side * sway * Mathf.Lerp(0.55f, 1f, Rand());
                kick = side * Mathf.Lerp(1.4f, 2.6f, Rand());
            }
            Yank = Mathf.Max(0f, Mathf.Sin(phase * Mathf.PI * 2f));
            Speed = want * (0.72f + 0.62f * Yank);
            swayNow = Mathf.MoveTowards(swayNow, swayTarget, dt * 3.4f);

            Vector3 dir = Advance(player, Speed * dt);
            Vector3 across = new Vector3(dir.z, 0, -dir.x), q = onPath + across * swayNow;
            Kick = across * kick; kick = 0f;
            q = Clear(q, 0.28f);
            q.y = height + 0.26f * Yank;
            Position = Vector3.MoveTowards(Position, q, 7.5f * dt);
            return Position;
        }

        float Remaining(Vector3 player)
        {
            Vector3 at = onPath; float d = 0;
            for (int i = next; i < crumbs.Count; i++) { d += Vector3.Distance(at, crumbs[i]); at = crumbs[i]; }
            return d + Vector3.Distance(at, player);
        }

        Vector3 lastDir = Vector3.forward;
        Vector3 Advance(Vector3 player, float dist)
        {
            while (dist > 0f)
            {
                Vector3 to = next < crumbs.Count ? crumbs[next] : player, d = to - onPath;
                float len = d.magnitude;
                if (len > 1e-4f) lastDir = Vector3.Slerp(lastDir, d / len, 0.35f).normalized;
                if (len > dist) { onPath += d / len * dist; break; }
                onPath = to; dist -= len;
                if (next < crumbs.Count) next++; else break;
            }
            return lastDir;
        }

        Vector3 Clear(Vector3 q, float r)                            // keep the rope itself out of walls (it may pass over dumpsters)
        {
            foreach (var b in walls)
            {
                if (b.max.y < 3f || b.min.y > 1f) continue;
                float x0 = q.x - (b.min.x - r), x1 = b.max.x + r - q.x, z0 = q.z - (b.min.z - r), z1 = b.max.z + r - q.z;
                if (x0 <= 0 || x1 <= 0 || z0 <= 0 || z1 <= 0) continue;
                float m = Mathf.Min(Mathf.Min(x0, x1), Mathf.Min(z0, z1));
                q += m == x0 ? Vector3.left * m : m == x1 ? Vector3.right * m : m == z0 ? Vector3.back * m : Vector3.forward * m;
            }
            return q;
        }
    }

    /// <summary>The scripted drag at the end of the cutscene: towards the player, into the bins, off both walls.</summary>
    public static class RevealDrag
    {
        // time, along the alley towards the street, across it, lift
        static readonly Vector4[] keys =
        {
            new Vector4(0f, 0f, 0f, 0f), new Vector4(0.7f, 0f, 0f, 0.12f), new Vector4(1.25f, 0.7f, 0.5f, 0.02f), new Vector4(1.75f, 1.7f, -1.45f, 0.20f), new Vector4(2.5f, 2.7f, -1.25f, 0f),
            new Vector4(3.05f, 3.2f, 1.45f, 0.26f), new Vector4(3.7f, 3.7f, 1.2f, 0f), new Vector4(4.25f, 4.4f, -1.45f, 0.22f), new Vector4(4.7f, 4.8f, -1.0f, 0f), new Vector4(5.3f, 5.3f, 0.1f, 0.05f)
        };
        public const float Duration = 5.3f;

        public static Vector3 Offset(float t)
        {
            for (int i = 0; i < keys.Length - 1; i++)
                if (t < keys[i + 1].x)
                {
                    float u = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(keys[i].x, keys[i + 1].x, t));
                    Vector4 k = Vector4.Lerp(keys[i], keys[i + 1], u);
                    return new Vector3(-k.y, k.w, k.z);
                }
            Vector4 e = keys[keys.Length - 1];
            return new Vector3(-e.y, e.w, e.z);
        }
    }
}
