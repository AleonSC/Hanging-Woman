using System.Collections;
using UnityEngine;

namespace HangingWoman
{
    /// <summary>First-person body: walking, looking, phone, umbrella, torch and the reaching hand.</summary>
    [RequireComponent(typeof(CharacterController))]
    public class PlayerRig : MonoBehaviour
    {
        public enum Control { None, Street, Free, Chase }
        public enum PhonePose { Browse, Lowered, Torch, Ending, Away }

        [Header("Body")]
        public Transform head;
        public Camera view;
        public Transform bodyMount;
        [Header("Hands")]
        public Transform phone;
        public Transform umbrella, reach;
        public Renderer phoneScreen, phoneOverlay;
        public Renderer[] umbrellaHand = new Renderer[0];
        public Texture torchScreen, endScreen;
        public Light torch, screenGlow;
        [Header("Pace (m/s)")]
        public float strollSpeed = 1.6f;
        public float walkSpeed = 1.95f, runSpeed = 4.95f, strafeSpeed = 4.2f, backSpeed = 2.5f;

        [System.NonSerialized] public Control control = Control.None;
        [System.NonSerialized] public PhonePose phonePose = PhonePose.Browse;
        /// <summary>0 calm, 1 terrified: shakes the hands and the torch.</summary>
        [System.NonSerialized] public float fear;
        /// <summary>0 hidden, 1 stretched out.</summary>
        [System.NonSerialized] public float reaching;

        public bool HasUmbrella { get; private set; } = true;
        public Vector3 Eye => head.position;
        public float Speed => new Vector3(velocity.x, 0f, velocity.z).magnitude;
        /// <summary>For the rain: canopy centre and radius.</summary>
        public Vector4 Canopy
        {
            get
            {
                if (!HasUmbrella) return new Vector4(0f, -100f, 0f, 0f);
                Vector3 c = umbrella.position + umbrella.up * 0.78f;
                return new Vector4(c.x, c.y, c.z, 0.6f);
            }
        }

        static readonly int BaseMap = Shader.PropertyToID("_BaseMap"), BaseMapST = Shader.PropertyToID("_BaseMap_ST");
        CharacterController body;
        MaterialPropertyBlock block;
        Vector3 velocity;
        float yaw, pitch, yawVelocity, pitchVelocity, lane = 2.1f, back, trauma, stride, bobWeight, roll;
        int foot = 1;

        // scripted moves
        bool gazing, walking;
        Vector3 gazeAt, walkTo;
        float gazeTime = 0.5f, walkPace;

        // phone feed
        float scroll, scrollGoal, nextFlick, reachNow;
        Quaternion torchAim = Quaternion.identity;

        void Awake()
        {
            body = GetComponent<CharacterController>();
            block = new MaterialPropertyBlock();
            torch.enabled = false;
            phoneOverlay.enabled = false;
            reach.gameObject.SetActive(false);
            yaw = transform.eulerAngles.y;
        }

        // ------------------------------------------------------------------ orders from the director

        public void Teleport(Vector3 position, float heading)
        {
            body.enabled = false;
            transform.SetPositionAndRotation(position, Quaternion.Euler(0f, heading, 0f));
            body.enabled = true;
            yaw = heading; pitch = 6f; velocity = Vector3.zero; torchAim = Quaternion.Euler(pitch, yaw, 0f);
        }

        public void TakeOver() { control = Control.None; velocity = Vector3.zero; back = 0f; }

        public void Give(Control c) { control = c; gazing = walking = false; yaw = Mathf.DeltaAngle(0f, yaw); }

        /// <summary>Turn to look at a point; <paramref name="seconds"/> is roughly how long it takes.</summary>
        public void Gaze(Vector3 point, float seconds) { gazing = true; gazeAt = point; gazeTime = seconds; }

        /// <summary>Whip round with no easing at all.</summary>
        public void Snap(Vector3 point)
        {
            Aim(point, out yaw, out pitch);
            gazing = true; gazeAt = point; gazeTime = 0.08f; yawVelocity = pitchVelocity = 0f;
        }

        public IEnumerator Walk(Vector3 to, float pace)
        {
            StartWalk(to, pace);
            for (float t = 0f; walking && t < 12f; t += Time.deltaTime) yield return null;
            walking = false;
        }

        public void StartWalk(Vector3 to, float pace) { walking = true; walkTo = to; walkPace = pace; }

        public void Torch(bool on)
        {
            torch.enabled = on;
            if (on) torchAim = view.transform.rotation;
            Sound.Flat("torch_click", 0.8f);
        }

        public void Shake(float amount) => trauma = Mathf.Clamp01(trauma + amount);

        public void DropUmbrella(bool silently = false)
        {
            if (!HasUmbrella) return;
            HasUmbrella = false;
            foreach (Renderer r in umbrellaHand) r.enabled = false;
            if (silently) { umbrella.gameObject.SetActive(false); return; }
            umbrella.SetParent(null, true);
            var box = umbrella.gameObject.AddComponent<BoxCollider>();
            box.center = new Vector3(0f, 0.72f, 0f); box.size = new Vector3(1.05f, 0.3f, 1.05f);
            Physics.IgnoreCollision(box, body);
            var rb = umbrella.gameObject.AddComponent<Rigidbody>();
            rb.mass = 0.5f; rb.linearDamping = 1.1f; rb.angularDamping = 0.8f;
            rb.linearVelocity = -transform.forward * 0.9f + transform.right * 0.4f;
            rb.angularVelocity = transform.right * -1.4f + Vector3.up * 0.8f;
            Sound.At("umbrella_drop", transform.position, 0.9f, 1f, 20f, 0.35f);
        }

        /// <summary>The rope has them.</summary>
        public IEnumerator Hoist(float metres, float seconds)
        {
            body.enabled = false;
            Vector3 from = transform.position;
            for (float t = 0f; t < 1f; t += Time.deltaTime / seconds)
            {
                transform.position = from + Vector3.up * (metres * t * t);
                roll = Mathf.Sin(t * 9f) * 9f * t;
                yield return null;
            }
        }

        // ------------------------------------------------------------------ every frame

        void Update()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f) return;
            Look(dt);
            Move(dt);
            Bob(dt);
        }

        void Aim(Vector3 point, out float toYaw, out float toPitch)
        {
            Vector3 d = point - head.position;
            float flat = new Vector2(d.x, d.z).magnitude;
            toYaw = flat > 0.05f ? Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg : yaw;
            toPitch = Mathf.Clamp(-Mathf.Atan2(d.y, flat) * Mathf.Rad2Deg, -84f, 80f);
        }

        void Look(float dt)
        {
            if (control == Control.None)
            {
                if (gazing)
                {
                    Aim(gazeAt, out float toYaw, out float toPitch);
                    yaw = Mathf.SmoothDampAngle(yaw, toYaw, ref yawVelocity, gazeTime * 0.4f, 900f, dt);
                    pitch = Mathf.SmoothDamp(pitch, toPitch, ref pitchVelocity, gazeTime * 0.4f, 900f, dt);
                }
            }
            else
            {
                Vector2 look = GameInput.Look;
                yaw += look.x; pitch -= look.y;
                bool street = control == Control.Street;
                if (street) yaw = Mathf.Clamp(yaw, -58f, 58f);
                pitch = Mathf.Clamp(pitch, street ? -35f : -80f, street ? 50f : 75f);
            }
            back = Mathf.MoveTowards(back, control == Control.Chase && GameInput.LookBack ? 1f : 0f, dt / 0.16f);
            transform.rotation = Quaternion.Euler(0f, yaw, 0f);
            head.localRotation = Quaternion.Euler(pitch, Mathf.SmoothStep(0f, 1f, back) * 174f, 0f);
        }

        void Move(float dt)
        {
            Vector2 stick = control == Control.None ? Vector2.zero : GameInput.Move;
            Vector3 want = Vector3.zero;
            float grip = 9f;
            switch (control)
            {
                case Control.Street:                                 // forward or not at all
                    float forward = Mathf.Max(0f, stick.y);
                    lane = Mathf.Clamp(lane + stick.x * dt * 0.8f, 1.5f, 2.8f);
                    want = new Vector3(Mathf.Clamp((lane - transform.position.x) * 1.6f, -0.6f, 0.6f) * forward, 0f, forward * strollSpeed);
                    break;
                case Control.Free:
                    want = transform.rotation * new Vector3(stick.x, 0f, stick.y) * (stick.y < 0f ? walkSpeed * 0.7f : walkSpeed);
                    break;
                case Control.Chase:
                    want = transform.rotation * new Vector3(stick.x * strafeSpeed, 0f, stick.y * (stick.y < 0f ? backSpeed : runSpeed));
                    want = Vector3.ClampMagnitude(want, runSpeed);
                    grip = 7f;
                    break;
                case Control.None:
                    if (walking)
                    {
                        Vector3 d = walkTo - transform.position; d.y = 0f;
                        if (d.magnitude < 0.06f) walking = false;
                        else want = d.normalized * Mathf.Min(walkPace, d.magnitude * 4f);
                    }
                    break;
            }
            velocity = Vector3.Lerp(velocity, want, 1f - Mathf.Exp(-grip * dt));
            if (body.enabled) body.Move((velocity + Vector3.down * 3f) * dt);
        }

        void OnControllerColliderHit(ControllerColliderHit hit)
        {
            Rigidbody rb = hit.rigidbody;
            if (rb == null || rb.isKinematic || hit.moveDirection.y < -0.3f) return;
            Vector3 push = new Vector3(hit.moveDirection.x, 0.12f, hit.moveDirection.z);
            rb.AddForceAtPosition(push * (Speed * 0.35f), hit.point, ForceMode.VelocityChange);
        }

        void Bob(float dt)
        {
            float speed = Speed;
            bool running = speed > 3f;
            float length = running ? 1.25f : 0.74f;
            stride += speed * dt / length;
            bobWeight = Mathf.MoveTowards(bobWeight, Mathf.Clamp01(speed / 1.2f), dt * 4f);
            if (stride >= 1f)
            {
                stride -= 1f; foot = -foot;
                Sound.At("step_", transform.position + transform.right * (0.12f * foot), running ? 0.75f : 0.42f, Random.Range(0.92f, 1.08f), 12f);
            }
            float dip = Mathf.Sin(stride * Mathf.PI), size = running ? 0.052f : 0.02f;
            float breath = Mathf.Sin(Time.time * Mathf.Lerp(1.5f, 4.2f, fear)) * Mathf.Lerp(0.004f, 0.009f, fear);
            Vector3 offset = new Vector3(dip * foot * size * 0.55f, dip * size - size * 0.5f, 0f) * bobWeight + Vector3.up * breath;

            trauma = Mathf.MoveTowards(trauma, 0f, dt * 1.5f);
            float s = trauma * trauma, t = Time.time * 23f;
            Vector3 jolt = new Vector3(Mathf.PerlinNoise(t, 1f) - 0.5f, Mathf.PerlinNoise(t, 2f) - 0.5f, Mathf.PerlinNoise(t, 3f) - 0.5f) * 2f;
            view.transform.localPosition = offset + jolt * (0.05f * s);
            view.transform.localRotation = Quaternion.Euler(jolt.x * 7f * s, jolt.y * 7f * s, jolt.z * 6f * s + dip * foot * bobWeight * (running ? 0.9f : 0.3f) + roll);
        }

        void LateUpdate()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f) return;
            Phone(dt);
            Vector3 tremble = new Vector3(Mathf.PerlinNoise(Time.time * 9f, 5f) - 0.5f, Mathf.PerlinNoise(Time.time * 9f, 6f) - 0.5f, 0f) * (0.012f * fear);

            Vector3 at; Quaternion turn;
            switch (phonePose)
            {
                case PhonePose.Browse: at = new Vector3(-0.075f, -0.115f, 0.33f); turn = Quaternion.Euler(16f, 0f, 0f) * Quaternion.Euler(0f, -9f, 0f); break;
                case PhonePose.Lowered: at = new Vector3(-0.17f, -0.2f, 0.36f); turn = Quaternion.Euler(24f, -9f, 0f); break;
                case PhonePose.Torch: at = new Vector3(-0.17f, -0.17f, 0.34f); turn = Quaternion.Euler(14f, -9f, 3f); break;
                case PhonePose.Ending: at = new Vector3(-0.012f, -0.028f, 0.235f); turn = Quaternion.Euler(5f, -2f, 0f); break;
                default: at = new Vector3(-0.2f, -0.55f, 0.25f); turn = Quaternion.Euler(50f, -9f, 0f); break;
            }
            float ease = 1f - Mathf.Exp(-6f * dt);
            float sway = Mathf.Sin(stride * Mathf.PI) * foot * bobWeight * (Speed > 3f ? 0.022f : 0.006f);
            phone.localPosition = Vector3.Lerp(phone.localPosition, at + tremble + new Vector3(sway, -Mathf.Abs(sway), 0f), ease);
            phone.localRotation = Quaternion.Slerp(phone.localRotation, turn, ease);

            if (HasUmbrella)
            {
                umbrella.localPosition = new Vector3(0.27f, -0.43f, 0.4f) + new Vector3(0f, Mathf.Sin(stride * Mathf.PI) * 0.01f * bobWeight, 0f);
                umbrella.localRotation = Quaternion.Euler(0f, 0f, 5f + Mathf.Sin(Time.time * 1.1f) * 1.2f) * Quaternion.Euler(-4f + Mathf.Sin(Time.time * 1.7f), 0f, 0f);
            }

            reachNow = Mathf.MoveTowards(reachNow, reaching, dt / 1.6f);
            if (reach.gameObject.activeSelf != reachNow > 0.01f) reach.gameObject.SetActive(reachNow > 0.01f);
            if (reachNow > 0.01f)
            {
                float r = Mathf.SmoothStep(0f, 1f, reachNow);
                reach.localPosition = Vector3.Lerp(new Vector3(0.24f, -0.5f, 0.1f), new Vector3(0.13f, -0.16f, 0.42f), r) + tremble * 1.5f;
                reach.localRotation = Quaternion.Slerp(Quaternion.Euler(30f, -12f, 0f), Quaternion.Euler(-8f, 0f, 0f) * Quaternion.Euler(0f, -12f, 0f), r);
            }

            torchAim = Quaternion.Slerp(torchAim, view.transform.rotation, 1f - Mathf.Exp(-13f * dt));   // the beam lags the head
            torch.transform.SetPositionAndRotation(view.transform.TransformPoint(new Vector3(-0.12f, -0.02f, 0.3f)),
                torchAim * Quaternion.Euler((tremble.y + sway * 0.5f) * 90f, (tremble.x + sway) * 90f, 0f));
        }

        void Phone(float dt)
        {
            bool overlay = phonePose == PhonePose.Ending || (phonePose == PhonePose.Torch && torch.enabled);
            phoneOverlay.enabled = overlay;
            phoneScreen.enabled = !overlay;
            screenGlow.enabled = phonePose != PhonePose.Away;
            if (overlay)
            {
                phoneOverlay.GetPropertyBlock(block);
                block.SetTexture(BaseMap, phonePose == PhonePose.Ending ? endScreen : torchScreen);
                phoneOverlay.SetPropertyBlock(block);
                return;
            }
            if (Time.time > nextFlick && phonePose == PhonePose.Browse)   // a thumb with nothing better to do
            {
                nextFlick = Time.time + Random.Range(1.3f, 4.5f);
                scrollGoal = Mathf.Min(scrollGoal + Random.Range(0.035f, 0.13f), 0.75f);
                if (scrollGoal >= 0.75f && Random.value < 0.3f) scrollGoal = 0f;
            }
            scroll = Mathf.Lerp(scroll, scrollGoal, 1f - Mathf.Exp(-5f * dt));
            phoneScreen.GetPropertyBlock(block);
            block.SetVector(BaseMapST, new Vector4(1f, 1f, 0f, -scroll));
            phoneScreen.SetPropertyBlock(block);
        }
    }
}
