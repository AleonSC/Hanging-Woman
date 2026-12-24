using System.Collections;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace HangingWoman
{
    /// <summary>
    /// The whole night, in order: title, the walk home, the stains, the alley, the reveal, the chase, the mart.
    /// Each act is one coroutine, so the story reads top to bottom.
    /// </summary>
    public class GameDirector : MonoBehaviour
    {
        enum Checkpoint { Street, Alley, Chase }
        static Checkpoint resume = Checkpoint.Street;

        // Play mode starts without a domain reload in this project, so statics have to be put back by hand.
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() => resume = Checkpoint.Street;

        [Header("Cast")]
        public PlayerRig player;
        public LimpWoman woman;
        [Header("World")]
        public Shopfront[] shops = new Shopfront[0];
        public BloodTrail blood;
        public StormSky storm;
        public SlidingGate streetGate, sideGate;
        public LightGroup sideGateLamp, mart;
        public Shutter martShutter;
        [Tooltip("Lit only while the player can see the street.")] public LightGroup[] streetLights = new LightGroup[0];
        [Tooltip("The lamps nearest the alley mouth: these stay on until the player is deep in the maze.")] public LightGroup[] mouthLights = new LightGroup[0];
        [Header("Screen")]
        public Hud hud;
        public ScreenFx fx;

        // Places, in metres. z runs up the street, x into the alley.
        static readonly Vector3 Home = new Vector3(2f, 0.05f, 0f), AlleyMouth = new Vector3(2.2f, 0.05f, 52f), ChaseStart = new Vector3(12.6f, 0.05f, 59.7f);
        const float StainsAt = 35.8f, FreeRoamAt = 54.5f, TooFar = 71f, SheIsClose = 15.6f, CatchDistance = 0.95f;
        static readonly Bounds MartDoor = new Bounds(new Vector3(60.5f, 1.5f, 108.9f), new Vector3(15f, 3f, 2.4f));   // deep, so she is always pushed back outside

        AudioSource rainLoop, umbrellaLoop, droneLoop, heartLoop, breathLoop, calmLoop, chaseLoop, martLoop;
        float drone, music, rainLevel = 0.75f, hush = 1f;
        bool paused;

        void Start()
        {
            Time.timeScale = 1f; AudioListener.pause = false;
            Cursor.lockState = CursorLockMode.Locked; Cursor.visible = false;
            QualitySettings.vSyncCount = 1;

            rainLoop = Sound.Loop("rain_loop"); umbrellaLoop = Sound.Loop("umbrella_loop"); droneLoop = Sound.Loop("drone_loop");
            heartLoop = Sound.Loop("heart_loop"); breathLoop = Sound.Loop("breath_loop"); calmLoop = Sound.Loop("breath_calm_loop"); chaseLoop = Sound.Loop("chase_loop");
            if (mart != null) martLoop = Sound.Loop("mart_loop", mart.transform, 0.6f, 22f);

            woman.IgnoreCollisionsWith(player.GetComponent<CharacterController>());
            woman.Slammed += OnSlam;
            sideGateLamp.power = 0f;

            switch (resume)
            {
                case Checkpoint.Alley: StartCoroutine(FromAlley()); break;
                case Checkpoint.Chase: StartCoroutine(FromChase()); break;
                default: StartCoroutine(TitleScreen()); break;
            }
        }

        void OnDestroy() { if (woman != null) woman.Slammed -= OnSlam; }

        void OnSlam(float speed, Vector3 at)
        {
            float near = Mathf.InverseLerp(14f, 1f, Vector3.Distance(at, player.Eye));
            player.Shake(near * Mathf.Clamp01(speed / 6f) * 0.55f);
        }

        // ================================================================== act 1: the street

        IEnumerator TitleScreen()
        {
            player.Teleport(Home, 0f);
            player.Gaze(new Vector3(2.2f, 1.1f, 14f), 0.5f);
            hud.Cut(1f);
            yield return new WaitForSeconds(0.6f);
            hud.Fade(0.12f, 3.5f);
            hud.Title(true, "press any key to walk home");
            yield return new WaitForSeconds(0.8f);
            while (!GameInput.Continue) yield return null;
            Sound.Flat("phone_ping", 0.6f);
            hud.Title(false); hud.Fade(0f, 1.5f);
            yield return new WaitForSeconds(0.9f);
            player.Give(PlayerRig.Control.Street);
            hud.Prompt("W   walk          mouse   look", 7f);
            yield return Street();
        }

        IEnumerator Street()
        {
            bool grumbled = false;
            while (player.transform.position.z < StainsAt)
            {
                if (!grumbled && player.transform.position.z > 16f) { grumbled = true; StartCoroutine(hud.Think("Everything's closing early tonight.", 2.6f)); }
                yield return null;
            }

            // Just past the edge of the phone, something on the wet pavement.
            player.TakeOver();
            player.phonePose = PlayerRig.PhonePose.Lowered;
            player.Gaze(new Vector3(0.95f, 0f, 40.4f), 1.1f);
            blood.Wash();
            Sound.Flat("sting_small", 0.7f);
            drone = 0.25f;
            yield return new WaitForSeconds(1.2f);
            yield return hud.Think("...What is that?", 2f);
            player.Gaze(new Vector3(2.2f, 0f, 46f), 1.4f);
            yield return hud.Think("Blood. Two lines of it, side by side.", 2.6f);
            player.Give(PlayerRig.Control.Street);
            StartCoroutine(hud.Think("The rain's washing it away.", 2.6f));
            while (player.transform.position.z < FreeRoamAt) yield return null;
            yield return Alley();
        }

        IEnumerator FromAlley()
        {
            hud.Cut(1f);
            foreach (Shopfront s in shops) s.CloseNow();
            player.Teleport(AlleyMouth, 0f);
            player.phonePose = PlayerRig.PhonePose.Lowered;
            blood.Wash(); drone = 0.25f;
            yield return new WaitForSeconds(0.4f);
            hud.Fade(0f, 1.5f);
            yield return Alley();
        }

        // ================================================================== act 2: the alley

        IEnumerator Alley()
        {
            player.Give(PlayerRig.Control.Free);
            bool turned = false, seen = false;
            while (true)
            {
                Vector3 p = player.transform.position;
                if (!turned && p.z > 56.5f && p.x < 4f) { turned = true; StartCoroutine(hud.Think("They go into the alley.", 2.4f)); }
                drone = Mathf.Lerp(0.25f, 0.75f, Mathf.InverseLerp(4f, 15f, p.x));
                player.fear = fx.dread = Mathf.InverseLerp(5f, 16f, p.x) * 0.4f;
                if (!seen && p.x > 10.5f) { seen = true; StartCoroutine(hud.Think("Hello? ...Is somebody there?", 2.6f)); }
                if (p.x > SheIsClose) break;
                if (p.z > TooFar) { yield return WalkedPast(); yield break; }
                yield return null;
            }
            yield return Reveal();
        }

        /// <summary>They followed their phone instead of the blood.</summary>
        IEnumerator WalkedPast()
        {
            player.TakeOver();
            player.StartWalk(player.transform.position + Vector3.forward * 6f, 1.2f);
            Sound.At("creak_long", player.transform.position - Vector3.forward * 7f + Vector3.up * 3f, 1f, 0.9f, 40f);
            yield return hud.FadeAndWait(1f, 2.5f);
            hush = 0.35f;
            hud.Card("You kept walking.", "Behind you, a rope creaks.          any key   go back");
            yield return Continue(1.6f);
            Reload(Checkpoint.Alley);
        }

        // ================================================================== act 3: the reveal

        IEnumerator Reveal()
        {
            storm.ambientStrikes = false;
            hud.Hush(); hud.Bars(true);
            player.TakeOver();
            player.Gaze(woman.Chest, 1.2f);
            yield return player.Walk(new Vector3(17.6f, 0f, 59.6f), 0.9f);
            yield return hud.Think("I can't see a thing.", 1.8f);

            // The light goes on.
            player.phonePose = PlayerRig.PhonePose.Torch;
            yield return new WaitForSeconds(0.7f);
            player.Torch(true);
            Sound.Flat("sting_small", 0.9f, 0.85f);
            fx.dread = player.fear = 0.55f; fx.Hit(0.35f);
            yield return new WaitForSeconds(1.6f);
            yield return hud.Think("Oh god.", 1.5f);
            yield return hud.Think("Should I... should I help her?", 2.4f);
            yield return hud.Think("Is that even a good idea?", 2.3f);

            // Umbrella down, one hand out.
            player.DropUmbrella();
            yield return new WaitForSeconds(0.9f);
            player.StartWalk(new Vector3(19.7f, 0f, 59.62f), 0.55f);
            yield return new WaitForSeconds(1.2f);
            player.reaching = 1f;
            fx.dread = player.fear = 0.7f;
            yield return new WaitForSeconds(2.6f);

            // Almost touching. Then: what is she hanging from?
            Vector3 knot = woman.Knot;
            for (float t = 0f; t < 1f; t += Time.deltaTime / 1.7f) { player.Gaze(Vector3.Lerp(woman.Chest, woman.Knot + Vector3.up * 0.25f, Mathf.SmoothStep(0f, 1f, t)), 0.35f); yield return null; }
            player.reaching = 0.45f;
            StartCoroutine(hud.Think("What's it even tied to?", 2.2f));
            yield return new WaitForSeconds(0.5f);
            for (float t = 0f; t < 1f; t += Time.deltaTime / 3.4f) { player.Gaze(knot + Vector3.up * (0.25f + 26f * t * t * t), 0.45f); yield return null; }
            storm.Strike(1f, 1.5f, new Vector3(0.12f, 1f, 0.05f), 1.1f);
            yield return new WaitForSeconds(1.9f);
            storm.Strike(0.7f, 2.6f, new Vector3(-0.1f, 1f, 0.05f), 1.4f);   // once more, so they can see that it has no end
            yield return hud.Think("It just... keeps going.", 2.4f);

            // They pause. The rain drops away.
            hush = 0.22f; drone = 0f;
            yield return new WaitForSeconds(1.7f);
            woman.TurnRound();
            Sound.At("creak_long", woman.Head, 1f, 0.95f, 40f);
            yield return new WaitForSeconds(1.25f);

            // Down.
            player.Snap(woman.Head);
            player.reaching = 0f;
            Sound.Flat("sting_reveal", 1f);
            fx.Hit(1f); player.Shake(0.8f);
            fx.dread = player.fear = 1f;
            hush = 1f;
            yield return new WaitForSeconds(0.95f);
            Sound.Flat("gasp", 0.9f);
            player.StartWalk(new Vector3(18.4f, 0f, 59.7f), 2.4f);
            for (float t = 0f; t < 0.7f; t += Time.deltaTime) { player.Gaze(woman.Head, 0.12f); yield return null; }

            // The rope starts to move, and brings her with it.
            woman.BeginDrag();
            drone = 1f;
            bool shut = false, opened = false;
            Vector3 from = player.transform.position;
            for (float t = 0f; t < RevealDrag.Duration; t += Time.deltaTime)
            {
                float u = t / RevealDrag.Duration;
                player.StartWalk(Vector3.Lerp(from, ChaseStart, Mathf.Clamp01(u * 1.08f)), 2.2f);
                player.Gaze(woman.Head + Vector3.down * 0.15f, 0.22f);
                if (!shut && t > 2.9f) { shut = true; StartCoroutine(streetGate.Move(false, 0.45f, "gate_slam")); }
                if (!opened && t > 4.5f) { opened = true; sideGateLamp.power = 1f; StartCoroutine(sideGate.Move(true, 0.9f, "gate_open")); }
                yield return null;
            }

            // The only way out.
            woman.BeginChase(player.transform, 1.8f);
            player.Gaze(new Vector3(11.5f, 1.2f, 64f), 0.35f);
            yield return new WaitForSeconds(0.55f);
            yield return Chase();
        }

        IEnumerator FromChase()
        {
            hud.Cut(1f);
            foreach (Shopfront s in shops) s.CloseNow();
            storm.ambientStrikes = false;
            blood.Wash();
            player.Teleport(ChaseStart, -20f);
            player.DropUmbrella(true);
            player.phonePose = PlayerRig.PhonePose.Torch; player.Torch(true);
            streetGate.Set(false); sideGate.Set(true); sideGateLamp.power = 1f;
            woman.Place(new Vector3(16.2f, 0f, 59.7f), true);
            fx.dread = player.fear = 1f; drone = 1f;
            yield return new WaitForSeconds(0.5f);
            hud.Fade(0f, 0.35f);
            woman.BeginChase(player.transform, 1.8f);
            yield return Chase();
        }

        // ================================================================== act 4: run

        IEnumerator Chase()
        {
            hud.Bars(false);
            player.Give(PlayerRig.Control.Chase);
            hud.Prompt("RUN", 2.4f);
            music = 0.85f;
            bool told = false;
            float began = Time.time;
            while (true)
            {
                Vector3 p = player.transform.position, n = woman.Neck;
                float gap = new Vector2(p.x - n.x, p.z - n.z).magnitude;
                float near = Mathf.InverseLerp(9f, 1.5f, gap);
                player.fear = Mathf.Lerp(0.55f, 1f, near); fx.dread = Mathf.Lerp(0.3f, 1f, near);
                music = Mathf.Lerp(0.6f, 1f, near);
                if (!told && Time.time - began > 4f) { told = true; hud.Prompt("Q   look behind", 3.5f); }
                if (gap < CatchDistance) { yield return Caught(); yield break; }
                if (p.z > 109.2f) { yield return Shelter(); yield break; }
                yield return null;
            }
        }

        IEnumerator Caught()
        {
            hud.ClearPrompt();
            player.TakeOver();
            player.Snap(woman.Head);
            Sound.Flat("noose_snap", 1f); Sound.Flat("sting_reveal", 0.8f, 0.9f);
            fx.Hit(1f); player.Shake(1f);
            music = 0f;
            Vector3 over = player.transform.position + Vector3.up * (LimpBody.PivotHeight + 0.4f);
            woman.Haul(over + (woman.Neck - player.transform.position).normalized * 0.7f, 3f);
            yield return new WaitForSeconds(0.45f);
            Sound.Flat("gasp", 1f, 0.92f);
            hud.Fade(1f, 1.1f);
            for (float t = 0f; t < 0.2f; t += Time.deltaTime) { player.Gaze(woman.Head, 0.1f); yield return null; }
            yield return player.Hoist(2.4f, 1.3f);
            hush = 0.25f; drone = 0.2f; player.fear = 0f;
            Sound.Flat("creak_long", 0.6f, 0.9f);
            hud.Card("There was room for one more.", "any key   try again");
            yield return Continue(1.4f);
            Reload(Checkpoint.Chase);
        }

        // ================================================================== act 5: the mart

        IEnumerator Shelter()
        {
            hud.ClearPrompt();
            player.TakeOver();
            woman.AddWall(MartDoor);
            player.StartWalk(new Vector3(60.5f, 0f, 111f), 3f);
            player.Gaze(new Vector3(60.5f, 1.4f, 108f), 0.5f);
            StartCoroutine(martShutter.Drop(0.4f, "shutter_slam", 1f));
            rainLevel = 0.28f; music = 0f;
            yield return new WaitForSeconds(0.7f);

            // She arrives anyway.
            float[] beats = { 0.5f, 1.3f, 1.6f, 2.2f };
            for (int i = 0; i < beats.Length; i++)
            {
                woman.Haul(new Vector3(60.5f + (i % 2 == 0 ? 0.7f : -0.6f), LimpBody.PivotHeight + 0.1f, 107.2f), 7f);
                woman.Kick(new Vector3(0f, 0f, 2.6f));
                Vector3 door = new Vector3(60.5f, 1.3f, 107.9f);
                Sound.At("thud_", door, 1f, 0.85f, 40f); Sound.At("can_", door, 0.9f, 0.55f, 40f);
                StartCoroutine(Rattle(0.35f));
                player.Shake(0.5f - i * 0.07f);
                yield return new WaitForSeconds(beats[i] * 0.55f);
                woman.Haul(new Vector3(60.5f, LimpBody.PivotHeight, 105.4f), 2.5f);
                yield return new WaitForSeconds(beats[i] * 0.45f);
            }
            woman.Haul(new Vector3(60.5f, 60f, 104f), 5f);           // and the rope takes her back up
            Sound.At("creak_long", new Vector3(60.5f, 3f, 106f), 0.7f, 0.8f, 30f);
            drone = 0f; hush = 0.5f; fx.dread = 0.15f; player.fear = 0.35f;
            yield return new WaitForSeconds(3.4f);
            yield return hud.Think("...She's gone.", 2.2f);
            player.fear = 0.1f;

            // One new message.
            Sound.Flat("phone_buzz", 0.9f);
            yield return new WaitForSeconds(1f);
            Sound.Flat("torch_click", 0.5f, 0.9f);
            player.torch.enabled = false;
            player.phonePose = PlayerRig.PhonePose.Ending;
            player.Gaze(player.Eye + new Vector3(0f, -0.35f, -2f), 0.7f);
            yield return new WaitForSeconds(5.2f);

            Vector3 above = player.Eye + new Vector3(0.05f, 1.2f, -0.5f);
            Sound.At("creak_long", above, 1f, 0.8f, 20f);
            hush = 0.15f;
            yield return new WaitForSeconds(1.1f);
            player.phonePose = PlayerRig.PhonePose.Away;
            player.Gaze(above, 1.1f);
            fx.dread = 0.7f;
            yield return new WaitForSeconds(1.5f);
            mart.flicker = true;
            yield return new WaitForSeconds(0.8f);
            Sound.Flat("power_off_", 1f, 0.85f);
            mart.power = 0f; mart.flicker = false;
            hud.Cut(1f);
            hush = 0f; player.fear = 0f;
            yield return new WaitForSeconds(1.8f);
            Sound.Flat("noose_snap", 0.8f, 0.8f);
            yield return new WaitForSeconds(1.6f);
            hud.Card("THE HANGING WOMAN", "any key   walk home again");
            yield return Continue(2f);
            Reload(Checkpoint.Street);
        }

        IEnumerator Rattle(float seconds)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                martShutter.down = 1f - 0.012f * Mathf.Abs(Mathf.Sin(t * 60f)) * (1f - t / seconds);
                yield return null;
            }
            martShutter.down = 1f;
        }

        // ================================================================== housekeeping

        IEnumerator Continue(float after)
        {
            yield return new WaitForSeconds(after);
            while (!GameInput.Continue) yield return null;
        }

        void Reload(Checkpoint at)
        {
            resume = at;
            Time.timeScale = 1f; AudioListener.pause = false;
            SceneManager.LoadScene(SceneManager.GetActiveScene().buildIndex);
        }

        void Update()
        {
            Pause();
            if (paused) return;
            Vector3 p = player.transform.position;
            foreach (Shopfront s in shops) s.PlayerAt(p.x < 6f ? p.z : -100f);
            blood.Tick(p);

            // Most lamps cast no shadows, so the street's are switched off once walls hide them.
            bool inAlley = p.x > 7.5f, inMaze = p.x > 7.5f && p.z > 66f;
            foreach (LightGroup g in streetLights) g.suppressed = inAlley;
            foreach (LightGroup g in mouthLights) g.suppressed = inMaze;

            Sound.Ease(rainLoop, rainLevel * hush, 0.7f);
            Sound.Ease(umbrellaLoop, player.HasUmbrella ? 0.42f * hush : 0f, 1.5f);
            Sound.Ease(droneLoop, drone * 0.6f, 0.4f);
            Sound.Ease(chaseLoop, music * 0.75f, 1.2f);
            Sound.Ease(heartLoop, Mathf.InverseLerp(0.35f, 0.9f, player.fear) * 0.75f, 0.8f);
            Sound.Ease(breathLoop, Mathf.InverseLerp(0.6f, 1f, player.fear) * 0.55f, 0.6f);
            Sound.Ease(calmLoop, player.fear < 0.6f && player.fear > 0.05f ? 0.35f : 0.12f, 0.3f);
        }

        void Pause()
        {
            if (GameInput.Pause) SetPaused(!paused);
            if (!paused) return;
            if (GameInput.Restart) { SetPaused(false); Reload(resume); }
            else if (GameInput.Quit)
            {
#if UNITY_EDITOR
                UnityEditor.EditorApplication.isPlaying = false;
#else
                Application.Quit();
#endif
            }
        }

        void SetPaused(bool on)
        {
            paused = on;
            Time.timeScale = on ? 0f : 1f;
            AudioListener.pause = on;
            Cursor.lockState = on ? CursorLockMode.None : CursorLockMode.Locked; Cursor.visible = on;
            hud.Paused(on);
        }
    }
}
