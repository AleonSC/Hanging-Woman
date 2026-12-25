using System;
using UnityEngine;

namespace HangingWoman
{
    // Mirrors the JSON written by Blender/scripts/city.py and woman.py (already in Unity axes).
    [Serializable] public class ShopDef { public string name; public float closeAt; public int side; public bool shutter; public bool closed; public Vector3 pos; }
    [Serializable] public class LightDef
    {
        public string name, kind, group;
        public Vector3 pos;
        public Color color;
        public float intensity, range, angle, pitch, yaw;
        public bool shadows;
    }
    [Serializable] public class ColliderDef { public string kind; public Vector3 center, size; }
    [Serializable] public class PropDef { public string model, group; public Vector3 pos; public float yaw; public bool dynamic; }

    [Serializable]
    public class LayoutData
    {
        public ShopDef[] shops;
        public LightDef[] lights;
        public ColliderDef[] colliders;
        public PropDef[] props;
        public string[] flickers;
        public int bloodCount;
        public Vector3 playerStart, womanPos;
        public Vector3[] chasePath, trail;
    }

    [Serializable] public class BoneDef { public string name, parent; public Vector3 head, tail; }
    [Serializable] public class RigData { public BoneDef[] bones; public Vector3 knot; }
}
