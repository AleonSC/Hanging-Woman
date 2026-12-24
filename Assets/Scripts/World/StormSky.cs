using System.Collections;
using UnityEngine;

namespace HangingWoman
{
    /// <summary>Lightning: sky glow, a hard flash of directional light, then thunder.</summary>
    public class StormSky : MonoBehaviour
    {
        public Light flash;
        public Material sky;
        [Tooltip("Linear values.")] public Color ambient = new Color(0.0165f, 0.0225f, 0.0345f), flashAmbient = new Color(0.16f, 0.19f, 0.27f);
        public float flashIntensity = 1.5f;
        public bool ambientStrikes = true;

        static readonly int Flash = Shader.PropertyToID("_Flash"), FlashDir = Shader.PropertyToID("_FlashDir");
        Material liveSky;
        float next, level;

        void Awake()
        {
            liveSky = new Material(sky);
            RenderSettings.skybox = liveSky;
            RenderSettings.ambientLight = ambient.gamma;
            flash.enabled = false;
            next = Time.time + 9f;
        }

        void OnDestroy() { if (liveSky != null) Destroy(liveSky); }

        void Update()
        {
            if (!ambientStrikes || Time.time < next) return;
            next = Time.time + Random.Range(15f, 32f);
            Strike(Random.Range(0.3f, 0.7f), Random.Range(1.4f, 3.2f), new Vector3(Random.Range(-1f, 1f), 0.6f, Random.Range(0.2f, 1f)));
        }

        public void Strike(float power, float thunderDelay, Vector3 direction, float hold = 0f)
        {
            StopAllCoroutines();
            StartCoroutine(Run(power, direction, hold));
            Sound.Flat(power > 0.8f ? "thunder_1" : "thunder_2", Mathf.Lerp(0.35f, 1f, power), Random.Range(0.9f, 1.05f), thunderDelay);
        }

        IEnumerator Run(float power, Vector3 direction, float hold)
        {
            liveSky.SetVector(FlashDir, direction.normalized);
            int strokes = Random.Range(2, 5);
            for (int s = 0; s < strokes; s++)
            {
                float peak = power * (s == 0 ? 1f : Random.Range(0.35f, 0.9f));
                Set(peak);
                yield return new WaitForSeconds(Random.Range(0.03f, 0.08f));
                if (s == 0 && hold > 0f)                             // a long, stuttering discharge
                    for (float t = 0f; t < hold; t += Time.deltaTime) { Set(peak * (0.55f + 0.45f * Mathf.PerlinNoise(t * 22f, 3f))); yield return null; }
                Set(peak * 0.25f);
                yield return new WaitForSeconds(Random.Range(0.03f, 0.12f));
            }
            for (float v = level; v > 0.002f; v *= Mathf.Exp(-Time.deltaTime * 7f)) { Set(v); yield return null; }
            Set(0f);
        }

        void Set(float v)
        {
            level = v;
            liveSky.SetFloat(Flash, v);
            flash.enabled = v > 0.003f;
            flash.intensity = v * flashIntensity;
            RenderSettings.ambientLight = Color.Lerp(ambient, flashAmbient, v).gamma;
        }
    }
}
