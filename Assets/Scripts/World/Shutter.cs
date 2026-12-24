using System.Collections;
using UnityEngine;

namespace HangingWoman
{
    /// <summary>A roller shutter made of slats. Slats above the box line are hidden, as if still wound up.</summary>
    public class Shutter : MonoBehaviour
    {
        public Transform[] slats = new Transform[0];
        public float travel = 2.8f, boxHeight = 2.75f;
        [Range(0, 1)] public float down;

        Vector3[] closed;
        float[] height;
        Renderer[] looks;
        float shown = -1f;

        public Vector3 Centre => looks != null && looks.Length > 0 ? looks[looks.Length / 2].bounds.center : transform.position;

        void Awake()
        {
            closed = new Vector3[slats.Length]; height = new float[slats.Length]; looks = new Renderer[slats.Length];
            for (int i = 0; i < slats.Length; i++)
            {
                closed[i] = slats[i].position;
                looks[i] = slats[i].GetComponentInChildren<Renderer>();
                height[i] = looks[i].bounds.center.y;
            }
            Show();
        }

        void Update() { if (down != shown) Show(); }

        void Show()
        {
            shown = down;
            float up = (1f - down) * travel;
            for (int i = 0; i < slats.Length; i++)
            {
                slats[i].position = closed[i] + Vector3.up * up;
                looks[i].enabled = height[i] + up < boxHeight;
            }
        }

        public IEnumerator Drop(float seconds, string sound = "shutter", float volume = 0.8f)
        {
            Vector3 at = Centre; at.y = 1.6f;
            Sound.At(sound, at, volume, Random.Range(0.94f, 1.05f), 34f);
            for (float t = 0f; t < 1f; t += Time.deltaTime / seconds)
            {
                down = Mathf.Lerp(t, t * t, 0.5f);
                yield return null;
            }
            down = 1f;
        }
    }
}
