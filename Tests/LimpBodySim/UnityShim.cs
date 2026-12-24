// Just enough of UnityEngine's maths to run LimpBody and RopeChase from the command line. Not used by the game.
using System;
namespace UnityEngine
{
    public struct Color { public float r, g, b, a; }
    public struct Vector4
    {
        public float x, y, z, w;
        public Vector4(float x, float y, float z, float w) { this.x = x; this.y = y; this.z = z; this.w = w; }
        public static Vector4 Lerp(Vector4 a, Vector4 b, float t) { t = Mathf.Clamp01(t); return new Vector4(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.z + (b.z - a.z) * t, a.w + (b.w - a.w) * t); }
    }
    public struct Vector3
    {
        public float x, y, z;
        public Vector3(float x, float y, float z) { this.x = x; this.y = y; this.z = z; }
        public static Vector3 zero => new Vector3(0, 0, 0); public static Vector3 up => new Vector3(0, 1, 0); public static Vector3 forward => new Vector3(0, 0, 1);
        public static Vector3 back => new Vector3(0, 0, -1); public static Vector3 left => new Vector3(-1, 0, 0); public static Vector3 right => new Vector3(1, 0, 0);
        public float sqrMagnitude => x * x + y * y + z * z; public float magnitude => MathF.Sqrt(sqrMagnitude);
        public Vector3 normalized { get { float m = magnitude; return m > 1e-5f ? this / m : zero; } }
        public static Vector3 operator +(Vector3 a, Vector3 b) => new Vector3(a.x + b.x, a.y + b.y, a.z + b.z);
        public static Vector3 operator -(Vector3 a, Vector3 b) => new Vector3(a.x - b.x, a.y - b.y, a.z - b.z);
        public static Vector3 operator -(Vector3 a) => new Vector3(-a.x, -a.y, -a.z);
        public static Vector3 operator *(Vector3 a, float s) => new Vector3(a.x * s, a.y * s, a.z * s); public static Vector3 operator *(float s, Vector3 a) => a * s;
        public static Vector3 operator /(Vector3 a, float s) => new Vector3(a.x / s, a.y / s, a.z / s);
        public static float Dot(Vector3 a, Vector3 b) => a.x * b.x + a.y * b.y + a.z * b.z;
        public static Vector3 Cross(Vector3 a, Vector3 b) => new Vector3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x);
        public static float Distance(Vector3 a, Vector3 b) => (a - b).magnitude;
        public static Vector3 Lerp(Vector3 a, Vector3 b, float t) => a + (b - a) * Mathf.Clamp01(t);
        public static Vector3 MoveTowards(Vector3 a, Vector3 b, float d) { var v = b - a; float m = v.magnitude; return m <= d || m == 0 ? b : a + v / m * d; }
        public static Vector3 Slerp(Vector3 a, Vector3 b, float t)
        {
            float ma = a.magnitude, mb = b.magnitude; if (ma < 1e-6f || mb < 1e-6f) return Lerp(a, b, t);
            float an = MathF.Acos(Mathf.Clamp(Dot(a, b) / (ma * mb), -1, 1)); if (an < 1e-3f || an > 3.14f) return Lerp(a, b, t);
            float s = MathF.Sin(an); return (a / ma * (MathF.Sin((1 - t) * an) / s) + b / mb * (MathF.Sin(t * an) / s)) * (ma + (mb - ma) * t);
        }
    }
    public struct Quaternion
    {
        public float x, y, z, w;
        public Quaternion(float x, float y, float z, float w) { this.x = x; this.y = y; this.z = z; this.w = w; }
        public static Quaternion identity => new Quaternion(0, 0, 0, 1);
        public static Quaternion operator *(Quaternion a, Quaternion b) => new Quaternion(a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y, a.w * b.y + a.y * b.w + a.z * b.x - a.x * b.z, a.w * b.z + a.z * b.w + a.x * b.y - a.y * b.x, a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z);
        public static Vector3 operator *(Quaternion q, Vector3 v) { var u = new Vector3(q.x, q.y, q.z); var t = Vector3.Cross(u, v) * 2f; return v + t * q.w + Vector3.Cross(u, t); }
        public static Quaternion Inverse(Quaternion q) => new Quaternion(-q.x, -q.y, -q.z, q.w);
        static Quaternion Norm(Quaternion q) { float m = MathF.Sqrt(q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w); return new Quaternion(q.x / m, q.y / m, q.z / m, q.w / m); }
        public static Quaternion AngleAxis(float deg, Vector3 a) { a = a.normalized; float h = deg * MathF.PI / 360f, s = MathF.Sin(h); return new Quaternion(a.x * s, a.y * s, a.z * s, MathF.Cos(h)); }
        public static Quaternion FromToRotation(Vector3 a, Vector3 b)
        {
            a = a.normalized; b = b.normalized; float d = Vector3.Dot(a, b);
            if (d < -0.99999f) { var ax = Vector3.Cross(MathF.Abs(a.x) < .9f ? Vector3.right : Vector3.up, a); return AngleAxis(180, ax); }
            var c = Vector3.Cross(a, b); return Norm(new Quaternion(c.x, c.y, c.z, 1 + d));
        }
        public static Quaternion LookRotation(Vector3 f, Vector3 up)
        {
            f = f.normalized; var r = Vector3.Cross(up, f).normalized; var u = Vector3.Cross(f, r);
            float m00 = r.x, m01 = u.x, m02 = f.x, m10 = r.y, m11 = u.y, m12 = f.y, m20 = r.z, m21 = u.z, m22 = f.z, t = m00 + m11 + m22; Quaternion q;
            if (t > 0) { float s = MathF.Sqrt(t + 1) * 2; q = new Quaternion((m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s, s / 4); }
            else if (m00 > m11 && m00 > m22) { float s = MathF.Sqrt(1 + m00 - m11 - m22) * 2; q = new Quaternion(s / 4, (m01 + m10) / s, (m02 + m20) / s, (m21 - m12) / s); }
            else if (m11 > m22) { float s = MathF.Sqrt(1 + m11 - m00 - m22) * 2; q = new Quaternion((m01 + m10) / s, s / 4, (m12 + m21) / s, (m02 - m20) / s); }
            else { float s = MathF.Sqrt(1 + m22 - m00 - m11) * 2; q = new Quaternion((m02 + m20) / s, (m12 + m21) / s, s / 4, (m10 - m01) / s); }
            return Norm(q);
        }
        public static Quaternion Slerp(Quaternion a, Quaternion b, float t)
        {
            float d = a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w; if (d < 0) { b = new Quaternion(-b.x, -b.y, -b.z, -b.w); d = -d; }
            float k0 = 1 - t, k1 = t; if (d < .9995f) { float an = MathF.Acos(d), s = MathF.Sin(an); k0 = MathF.Sin((1 - t) * an) / s; k1 = MathF.Sin(t * an) / s; }
            return Norm(new Quaternion(a.x * k0 + b.x * k1, a.y * k0 + b.y * k1, a.z * k0 + b.z * k1, a.w * k0 + b.w * k1));
        }
    }
    public static class Mathf
    {
        public const float PI = MathF.PI;
        public static float Clamp(float v, float a, float b) => v < a ? a : v > b ? b : v; public static float Clamp01(float v) => Clamp(v, 0, 1);
        public static float Lerp(float a, float b, float t) => a + (b - a) * Clamp01(t); public static float InverseLerp(float a, float b, float v) => Clamp01((v - a) / (b - a));
        public static float SmoothStep(float a, float b, float t) { t = Clamp01(t); return a + (b - a) * (t * t * (3 - 2 * t)); }
        public static float MoveTowards(float a, float b, float d) => MathF.Abs(b - a) <= d ? b : a + MathF.Sign(b - a) * d;
        public static float Min(float a, float b) => MathF.Min(a, b); public static float Max(float a, float b) => MathF.Max(a, b); public static float Abs(float a) => MathF.Abs(a);
        public static float Exp(float a) => MathF.Exp(a); public static float Sqrt(float a) => MathF.Sqrt(a); public static float Sin(float a) => MathF.Sin(a);
        public static float Atan2(float a, float b) => MathF.Atan2(a, b); public static float Floor(float a) => MathF.Floor(a);
    }
}
