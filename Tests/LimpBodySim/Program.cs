// Plays the whole encounter without Unity: idle hang, the turn, the cutscene drag, then a full chase with a simulated player.
// dotnet run --project Tests/LimpBodySim [-- frames.json]
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using System.Text.Json;
using HangingWoman;
using UnityEngine;

static class Program
{
    static int failures;
    const float HoldTwist = 5f;                                     // LimpWoman.TwistHold
    static void Check(bool ok, string what) { Console.WriteLine((ok ? "  ok    " : "  FAIL  ") + what); if (!ok) failures++; }
    static T Load<T>(string root, string f) => JsonSerializer.Deserialize<T>(File.ReadAllText(Path.Combine(root, "Assets/Data", f)), new JsonSerializerOptions { IncludeFields = true });

    static int Main(string[] args)
    {
        string root = Directory.GetCurrentDirectory();
        while (!Directory.Exists(Path.Combine(root, "Assets"))) root = Path.GetDirectoryName(root);
        var layout = Load<LayoutData>(root, "layout.json");
        var body = new LimpBody(Load<RigData>(root, "woman_rig.json"));
        foreach (var c in layout.colliders)
            if (c.kind == "wall" || c.kind == "prop") body.walls.Add(new LimpBody.Box { min = c.center - c.size * .5f, max = c.center + c.size * .5f });

        const float dt = 1f / 60f;
        var pose = new LimpBody.BonePose[body.BoneCount];
        var rope = new Vector3[40];
        var frames = new List<string>(); int tick = 0; float t = 0;
        Vector3 player = new Vector3(18.4f, 0, 59.7f);
        float worst = 0, worstWall = 0; bool nan = false; int hits = 0, slams = 0; float low = 9, high = -9;

        void Record(string phase)
        {
            if (tick++ % 4 != 0) return;
            body.Solve(pose); int n = body.RopePoints(rope, 380f);
            var sb = new StringBuilder(); var ci = CultureInfo.InvariantCulture;
            sb.Append("{\"t\":").Append(t.ToString("0.000", ci)).Append(",\"phase\":\"").Append(phase).Append("\",\"player\":[").Append(string.Join(",", F(player))).Append("],\"rope\":[");
            for (int i = 0; i < n; i++) sb.Append(i > 0 ? "," : "").Append('[').Append(string.Join(",", F(rope[i]))).Append(']');
            sb.Append("],\"bones\":[");
            for (int i = 0; i < pose.Length; i++) { var q = pose[i].delta; sb.Append(i > 0 ? "," : "").Append('[').Append(string.Join(",", F(pose[i].position))).Append(',').Append(string.Join(",", new[] { q.x, q.y, q.z, q.w }.Map(v => v.ToString("0.00000", ci)))).Append(']'); }
            frames.Add(sb.Append("]}").ToString());
        }
        string[] F(Vector3 v) => new[] { v.x, v.y, v.z }.Map(a => a.ToString("0.0000", CultureInfo.InvariantCulture));

        void Tick(string phase)
        {
            body.Step(dt); t += dt;
            worst = Math.Max(worst, body.WorstStretch());
            for (int i = 0; i < body.ParticleCount; i++) { var q = body.Particle(i); if (float.IsNaN(q.x + q.y + q.z)) nan = true; }
            foreach (var v in new[] { body.Head, body.Chest, body.Hips })
                foreach (var b in body.walls)
                    if (v.x > b.min.x && v.x < b.max.x && v.z > b.min.z && v.z < b.max.z && v.y < b.max.y && v.y > b.min.y)
                        worstWall = Math.Max(worstWall, Math.Min(Math.Min(v.x - b.min.x, b.max.x - v.x), Math.Min(v.z - b.min.z, b.max.z - v.z)));
            foreach (var i in body.impacts) { if (i.normal.y > .5f) continue; hits++; if (i.speed > 1.8f) slams++; }
            low = Math.Min(low, body.Head.y); high = Math.Max(high, body.Head.y);
            Record(phase);
        }

        Console.WriteLine("Idle hang");
        body.Place(layout.womanPos, -90f);                          // facing away: her front (-Z) turned to +X
        Vector3 home = body.pivot;
        float turned = 0;                                           // 90 s: as long as the walk up the street takes
        body.twistHold = HoldTwist;
        for (int i = 0; i < 90 * 60; i++)
        {
            body.pivot = home + new Vector3(MathF.Sin(t * .9f) * .02f, 0, MathF.Sin(t * .7f) * .035f); body.twistYaw = -90f + MathF.Sin(t * .43f) * 9f;
            if (i > 88 * 60) Tick("idle"); else { body.Step(dt); t += dt; }
            float off = body.Yaw + 90f; off -= MathF.Floor((off + 180f) / 360f) * 360f; turned = MathF.Max(turned, MathF.Abs(off));
        }
        Console.WriteLine($"    turned at most {turned:0} degrees off in 90 s");
        Check(turned < 30f, "keeps her back to the street the whole time");
        float drift = MathF.Abs(body.Hips.x - 21f) + MathF.Abs(body.Hips.z - 59.7f);
        Console.WriteLine($"    head {body.Head.y:0.00} m, hips drift {drift:0.00} m, toes {body.Particle(14).y:0.000}, worst stretch {worst:P1}");
        Check(!nan, "no NaN"); Check(body.Head.y > 1.45f && body.Head.y < 1.9f, "hangs at head height"); Check(drift < .35f, "hangs under the rope"); Check(worst < .06f, "joints hold together");
        Vector3 facing = Vector3.Cross(body.Particle(1) - body.Particle(0), Vector3.up);
        Check(facing.x > 0, "faces away from the street");
        body.Spin(180f); body.twistYaw = 90f; for (int i = 0; i < 30; i++) Tick("turned");
        facing = Vector3.Cross(body.Particle(1) - body.Particle(0), Vector3.up);
        Check(facing.x < 0, "faces the player after the turn");

        body.twistHold = 0f;

        Console.WriteLine("Cutscene drag");
        worst = 0; hits = slams = 0; low = 9; high = -9;
        for (float s = 0; s < RevealDrag.Duration; s += dt) { body.pivot = home + RevealDrag.Offset(s); player.x = 18.4f - 5.8f * Mathf.Clamp01(s / RevealDrag.Duration); Tick("drag"); }
        Console.WriteLine($"    {hits} wall contacts, {slams} slams, head {low:0.00}-{high:0.00} m, stretch {worst:P1}, gap {body.Chest.x - player.x:0.0} m");
        Check(slams >= 2, "hits the walls hard at least twice"); Check(body.Chest.x < 16.8f, "is dragged towards the player"); Check(body.Chest.x - player.x > 1.8f, "does not reach the player yet");

        foreach (var (speed, react) in new[] { (4.7f, .7f), (4.95f, .5f), (4.6f, 1.8f), (4f, .7f), (3.9f, .7f), (3.6f, .7f), (0f, 0f) })
        {
            Console.WriteLine($"Chase, player at {speed} m/s after {react} s");
            var keepBody = speed == 4.7f; float need = speed > 4.5f ? 1.5f : 0f;
            if (!keepBody) { body.Place(new Vector3(15.8f, 0, 59.7f), 90f); player = new Vector3(12.6f, 0, 59.7f); }
            var chase = new RopeChase(body.walls); chase.Begin(body.pivot, player, 1.8f);
            worst = worstWall = 0; hits = slams = 0; low = 9; high = -9;
            int leg = 1; float start = t, closest = 99; bool caught = false, escaped = false;
            while (t - start < 70 && !caught && !escaped)
            {
                float left = t - start < react ? 0 : speed * dt;       // time it takes to turn and run
                while (left > 0 && leg < layout.chasePath.Length)
                {
                    Vector3 d = layout.chasePath[leg] - player; float m = d.magnitude;
                    if (m <= left) { player = layout.chasePath[leg++]; left -= m; } else { player += d / m * left; left = 0; }
                }
                escaped = leg >= layout.chasePath.Length;
                body.pivot = chase.Step(player, dt); body.AddVelocity(chase.Kick, dt / 4f); Tick(keepBody ? "chase" : "x");
                float gap = Vector3.Distance(new Vector3(body.Neck.x, 0, body.Neck.z), player);
                closest = Math.Min(closest, gap); caught = gap < .95f;
            }
            Console.WriteLine($"    {(escaped ? "escaped" : caught ? "caught" : "timeout")} after {t - start:0.0} s, closest {closest:0.0} m, {hits} contacts, {slams} slams, head {low:0.00}-{high:0.00} m, stretch {worst:P1}, deepest wall overlap {worstWall:0.00} m");
            Check(!nan, "no NaN"); Check(worst < .30f, "joints hold together"); Check(worstWall < .12f, "stays out of the walls");
            if (speed > 4.5f) { Check(escaped, "a running player can escape"); Check(closest < 5.5f, "but it is close"); Check(closest > need, "and never unfair"); Check(slams >= 12, "she slams into things the whole way"); }
            else Check(caught, "a slow player is caught");
        }
        frames.RemoveAll(f => f.Contains("\"phase\":\"x\""));
        if (args.Length > 0) File.WriteAllText(args[0], "[" + string.Join(",\n", frames) + "]");
        Console.WriteLine(failures == 0 ? "ALL PASSED" : failures + " FAILED");
        return failures;
    }
    static U[] Map<T, U>(this T[] a, Func<T, U> f) => Array.ConvertAll(a, v => f(v));
}
