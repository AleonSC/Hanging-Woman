using UnityEngine;

namespace HangingWoman
{
    /// <summary>Bins, lids and boxes: they clatter when hit.</summary>
    [RequireComponent(typeof(Rigidbody))]
    public class KnockAbout : MonoBehaviour
    {
        public string sound = "can_";
        public float loudness = 1f;
        float quietUntil;

        void Start() { GetComponent<Rigidbody>().Sleep(); quietUntil = Time.time + 1f; }

        void OnCollisionEnter(Collision hit)
        {
            float speed = hit.relativeVelocity.magnitude;
            if (speed < 0.9f || Time.time < quietUntil || hit.contactCount == 0) return;
            quietUntil = Time.time + 0.14f;
            Sound.At(sound, hit.GetContact(0).point, loudness * Mathf.Clamp01(speed / 6f), Random.Range(0.9f, 1.12f), 30f);
        }
    }
}
