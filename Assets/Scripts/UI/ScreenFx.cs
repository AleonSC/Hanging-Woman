using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace HangingWoman
{
    /// <summary>Post-processing that tightens as things get worse.</summary>
    public class ScreenFx : MonoBehaviour
    {
        public Volume volume;
        [System.NonSerialized] public float dread;

        Vignette vignette;
        ChromaticAberration fringe;
        FilmGrain grain;
        LensDistortion lens;
        ColorAdjustments colour;
        float hit, dreadNow;

        void Awake()
        {
            VolumeProfile p = volume.profile;                        // a private copy
            p.TryGet(out vignette); p.TryGet(out fringe); p.TryGet(out grain); p.TryGet(out lens); p.TryGet(out colour);
        }

        public void Hit(float strength) => hit = Mathf.Max(hit, strength);

        void Update()
        {
            dreadNow = Mathf.MoveTowards(dreadNow, dread, Time.deltaTime * 0.7f);
            hit = Mathf.MoveTowards(hit, 0f, Time.deltaTime * 1.1f);
            float pulse = dreadNow * 0.05f * Mathf.Sin(Time.time * 7f);
            if (vignette != null) vignette.intensity.value = 0.3f + 0.2f * dreadNow + pulse + 0.15f * hit;
            if (fringe != null) fringe.intensity.value = 0.06f + 0.25f * dreadNow + 0.7f * hit;
            if (grain != null) grain.intensity.value = 0.25f + 0.35f * dreadNow;
            if (lens != null) lens.intensity.value = -0.06f * dreadNow - 0.28f * hit;
            if (colour != null) colour.saturation.value = -8f - 28f * dreadNow;
        }
    }
}
