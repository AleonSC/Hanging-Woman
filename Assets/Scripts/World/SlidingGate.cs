using System.Collections;
using UnityEngine;

namespace HangingWoman
{
    /// <summary>A barred gate. Built at its closed position; <see cref="slide"/> is where it goes when open.</summary>
    public class SlidingGate : MonoBehaviour
    {
        public Vector3 slide;
        public bool startsOpen;
        Vector3 closed;

        void Awake()
        {
            closed = transform.position;
            if (startsOpen) transform.position = closed + slide;
        }

        public void Set(bool open) => transform.position = closed + (open ? slide : Vector3.zero);

        public IEnumerator Move(bool open, float seconds, string sound, float volume = 1f)
        {
            Vector3 from = transform.position, to = closed + (open ? slide : Vector3.zero);
            Sound.At(sound, closed + Vector3.up * 1.4f, volume, 1f, 40f);
            for (float t = 0f; t < 1f; t += Time.deltaTime / seconds)
            {
                transform.position = Vector3.Lerp(from, to, open ? Mathf.SmoothStep(0f, 1f, t) : t * t);
                yield return null;
            }
            transform.position = to;
        }
    }
}
