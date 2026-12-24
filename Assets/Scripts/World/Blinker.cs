using UnityEngine;

namespace HangingWoman
{
    /// <summary>Hazard lights on a car nobody has come back to.</summary>
    [RequireComponent(typeof(LightGroup))]
    public class Blinker : MonoBehaviour
    {
        public float period = 0.8f;
        LightGroup group;
        void Awake() => group = GetComponent<LightGroup>();
        void Update() => group.power = Mathf.MoveTowards(group.power, Time.time % period < period * 0.5f ? 1f : 0f, Time.deltaTime * 14f);
    }
}
