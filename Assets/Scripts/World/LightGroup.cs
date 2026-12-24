using UnityEngine;

namespace HangingWoman
{
    /// <summary>Lights and glowing meshes that share a switch.</summary>
    public class LightGroup : MonoBehaviour
    {
        public Light[] lights = new Light[0];
        public Renderer[] glow = new Renderer[0];
        [Range(0, 1)] public float power = 1f;
        public bool flicker;
        /// <summary>Lights off but still glowing: used where a wall hides them, because most lights here cast no shadows.</summary>
        [System.NonSerialized] public bool suppressed;

        static readonly int EmissionColor = Shader.PropertyToID("_EmissionColor");
        float[] intensity;
        Color[][] emission;
        MaterialPropertyBlock block;
        float shown = -1f, seed;
        bool shownSuppressed;

        void Awake()
        {
            block = new MaterialPropertyBlock();
            seed = Mathf.Repeat(transform.position.x * 3.7f + transform.position.z * 1.3f + name.Length, 97f);
            intensity = new float[lights.Length];
            for (int i = 0; i < lights.Length; i++) intensity[i] = lights[i].intensity;
            emission = new Color[glow.Length][];
            for (int i = 0; i < glow.Length; i++)
            {
                Material[] mats = glow[i].sharedMaterials;
                emission[i] = new Color[mats.Length];
                for (int m = 0; m < mats.Length; m++)
                    emission[i][m] = mats[m] != null && mats[m].HasProperty(EmissionColor) ? mats[m].GetColor(EmissionColor) : Color.black;
            }
        }

        void Update()
        {
            float p = power * (flicker ? Flicker(Time.time) : 1f);
            if (Mathf.Abs(p - shown) > 0.004f || suppressed != shownSuppressed) Show(p);
        }

        /// <summary>A failing tube: mostly steady, with clusters of drop-outs.</summary>
        public float Flicker(float t)
        {
            float bout = Mathf.PerlinNoise(t * 0.45f, seed);
            float buzz = Mathf.PerlinNoise(t * 17f, seed + 31f);
            if (bout > 0.55f && buzz > 0.52f) return 0.12f;
            return 0.9f + 0.1f * buzz;
        }

        void Show(float p)
        {
            shown = p; shownSuppressed = suppressed;
            for (int i = 0; i < lights.Length; i++)
            {
                lights[i].enabled = p > 0.004f && !suppressed;
                lights[i].intensity = intensity[i] * p;
            }
            for (int i = 0; i < glow.Length; i++)
                for (int m = 0; m < emission[i].Length; m++)
                {
                    if (emission[i][m].maxColorComponent <= 0f) continue;
                    glow[i].GetPropertyBlock(block, m);
                    block.SetVector(EmissionColor, emission[i][m] * p);     // a vector, so it is not colour-converted twice
                    glow[i].SetPropertyBlock(block, m);
                }
        }
    }
}
