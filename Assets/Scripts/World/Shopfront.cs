using System.Collections;
using UnityEngine;

namespace HangingWoman
{
    /// <summary>Closes for the night as the player walks past: lights stutter, sign dies, shutter comes down.</summary>
    public class Shopfront : MonoBehaviour
    {
        public float closeAt;
        public bool startsClosed;
        public LightGroup lights, flats;
        public Shutter shutter;
        public ReflectionProbe probe;

        public bool Closing { get; private set; }

        void Start() { if (startsClosed) CloseNow(); }

        public void PlayerAt(float z) { if (!Closing && z > closeAt) StartCoroutine(Close()); }

        public void CloseNow()
        {
            Closing = true;
            if (lights != null) lights.power = 0f;
            if (shutter != null) shutter.down = 1f;
        }

        IEnumerator Close()
        {
            Closing = true;
            Vector3 here = transform.position;
            for (int i = 0; i < 3; i++)
            {
                lights.power = 0.25f; yield return new WaitForSeconds(Random.Range(0.04f, 0.09f));
                lights.power = 1f; yield return new WaitForSeconds(Random.Range(0.06f, 0.28f));
            }
            Sound.At("power_off_", here, 0.75f, Random.Range(0.92f, 1.08f), 30f);
            lights.power = 0.3f;                                     // the sign goes, a back light stays on while they lock up
            yield return new WaitForSeconds(0.5f);
            if (shutter != null) yield return shutter.Drop(2.1f);
            else yield return new WaitForSeconds(0.8f);
            lights.power = 0f;
            if (shutter == null) Sound.At("power_off_", here, 0.5f, 0.8f, 26f);
            if (probe != null) probe.RenderProbe();
            yield return new WaitForSeconds(Random.Range(1.5f, 3.5f));
            if (flats != null && Random.value < 0.6f) flats.power = 0f;   // and someone upstairs goes to bed
        }
    }
}
