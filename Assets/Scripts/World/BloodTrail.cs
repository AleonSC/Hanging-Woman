using UnityEngine;

namespace HangingWoman
{
    /// <summary>
    /// Two drag marks washing away. Every length of trail fades in the rain; the ones ahead of the player keep
    /// just enough colour to follow, the ones behind go for good.
    /// </summary>
    public class BloodTrail : MonoBehaviour
    {
        public Renderer[] lengths = new Renderer[0];
        [Tooltip("Seconds for the oldest stain to wash away once it has been seen.")] public float washSeconds = 26f;

        static readonly int BaseColor = Shader.PropertyToID("_BaseColor");
        MaterialPropertyBlock block;
        Vector3[] middle;
        float[] strength;
        bool washing;

        void Awake()
        {
            block = new MaterialPropertyBlock();
            middle = new Vector3[lengths.Length]; strength = new float[lengths.Length];
            for (int i = 0; i < lengths.Length; i++)
            {
                middle[i] = lengths[i].bounds.center;
                strength[i] = Mathf.Lerp(0.78f, 1f, i / (float)Mathf.Max(1, lengths.Length - 1));   // fresher towards her
                Show(i);
            }
        }

        public void Wash() => washing = true;

        public void Tick(Vector3 player)
        {
            if (!washing) return;
            int nearest = 0; float best = float.MaxValue;
            for (int i = 0; i < lengths.Length; i++)
            {
                float d = (middle[i] - player).sqrMagnitude;
                if (d < best) { best = d; nearest = i; }
            }
            for (int i = 0; i < lengths.Length; i++)
            {
                bool passed = i < nearest;
                float age = 1f - i / (float)lengths.Length;
                float rate = (passed ? 3.2f : 0.35f + 0.65f * age) / washSeconds;
                float floor = passed ? 0f : 0.42f;
                if (strength[i] <= floor) continue;
                strength[i] = Mathf.MoveTowards(strength[i], floor, rate * Time.deltaTime);
                Show(i);
            }
        }

        void Show(int i)
        {
            float a = strength[i];
            lengths[i].enabled = a > 0.01f;
            block.SetVector(BaseColor, new Vector4(Mathf.Lerp(1.25f, 1f, a), Mathf.Lerp(0.8f, 1f, a), Mathf.Lerp(0.8f, 1f, a), a));
            lengths[i].SetPropertyBlock(block);
        }
    }
}
