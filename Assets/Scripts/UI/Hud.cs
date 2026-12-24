using System.Collections;
using UnityEngine;
using UnityEngine.UI;

namespace HangingWoman
{
    /// <summary>Everything drawn over the picture. Built in code so there is no canvas to maintain.</summary>
    public class Hud : MonoBehaviour
    {
        public Font display, plain;

        Text title, tagline, thought, prompt, card, cardNote, pause;
        Image black, barTop, barBottom, pauseShade;
        float blackGoal = 1f, blackRate = 1f, barGoal, bar, titleGoal, titleNow, promptUntil, promptNow, cardNow, cardGoal, thoughtNow, thoughtGoal;

        public bool FadeDone => Mathf.Approximately(black.color.a, blackGoal);

        void Awake()
        {
            var canvas = gameObject.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay; canvas.sortingOrder = 10;
            var scale = gameObject.AddComponent<CanvasScaler>();
            scale.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize; scale.referenceResolution = new Vector2(1920, 1080); scale.matchWidthOrHeight = 1f;

            barTop = Box("Bar Top", Color.black); barBottom = Box("Bar Bottom", Color.black);
            thought = Label("Thought", plain, 34, new Vector2(0.5f, 0f), new Vector2(0, 150), FontStyle.Italic);
            prompt = Label("Prompt", plain, 28, new Vector2(0.5f, 0f), new Vector2(0, 80), FontStyle.Normal);
            black = Box("Black", Color.black); Stretch(black.rectTransform);
            title = Label("Title", display, 118, new Vector2(0.5f, 0.5f), new Vector2(0, 60), FontStyle.Normal);
            tagline = Label("Tagline", plain, 30, new Vector2(0.5f, 0.5f), new Vector2(0, -60), FontStyle.Normal);
            card = Label("Card", display, 60, new Vector2(0.5f, 0.5f), new Vector2(0, 40), FontStyle.Normal);
            cardNote = Label("Card Note", plain, 28, new Vector2(0.5f, 0.5f), new Vector2(0, -50), FontStyle.Normal);
            pauseShade = Box("Pause Shade", new Color(0, 0, 0, 0.75f)); Stretch(pauseShade.rectTransform);
            pause = Label("Pause", plain, 34, new Vector2(0.5f, 0.5f), Vector2.zero, FontStyle.Normal);
            title.text = "THE HANGING WOMAN";
            pause.text = "PAUSED\n\nEsc   resume\nR   restart from checkpoint\nX   quit";
            pause.color = Color.white;
            Paused(false);
            Apply();
        }

        Image Box(string label, Color c)
        {
            var go = new GameObject(label, typeof(RectTransform));
            go.transform.SetParent(transform, false);
            var i = go.AddComponent<Image>(); i.color = c; i.raycastTarget = false;
            return i;
        }

        static void Stretch(RectTransform r) { r.anchorMin = Vector2.zero; r.anchorMax = Vector2.one; r.offsetMin = r.offsetMax = Vector2.zero; }

        Text Label(string label, Font font, int size, Vector2 anchor, Vector2 at, FontStyle style)
        {
            var go = new GameObject(label, typeof(RectTransform));
            go.transform.SetParent(transform, false);
            var t = go.AddComponent<Text>();
            t.font = font; t.fontSize = size; t.fontStyle = style; t.alignment = TextAnchor.MiddleCenter; t.raycastTarget = false;
            t.horizontalOverflow = HorizontalWrapMode.Wrap; t.verticalOverflow = VerticalWrapMode.Overflow;
            t.color = new Color(0.92f, 0.93f, 0.95f, 0f); t.lineSpacing = 1.15f;
            RectTransform r = t.rectTransform;
            r.anchorMin = r.anchorMax = anchor; r.pivot = new Vector2(0.5f, 0.5f); r.anchoredPosition = at; r.sizeDelta = new Vector2(1500, 200);
            var shadow = go.AddComponent<Shadow>(); shadow.effectColor = new Color(0, 0, 0, 0.8f); shadow.effectDistance = new Vector2(2, -2);
            return t;
        }

        public void Fade(float to, float seconds) { blackGoal = to; blackRate = 1f / Mathf.Max(0.01f, seconds); }
        public IEnumerator FadeAndWait(float to, float seconds) { Fade(to, seconds); while (!FadeDone) yield return null; }
        public void Cut(float to) { blackGoal = to; blackRate = 1000f; black.color = new Color(0, 0, 0, to); }
        public void Title(bool on, string line = null) { titleGoal = on ? 1f : 0f; if (line != null) tagline.text = line; }
        public void Bars(bool on) => barGoal = on ? 1f : 0f;
        public void Prompt(string text, float seconds) { prompt.text = text; promptUntil = Time.time + seconds; }
        public void ClearPrompt() => promptUntil = 0f;
        public void Card(string text, string note) { card.text = text; cardNote.text = note; cardGoal = 1f; }
        public void Paused(bool on) { pauseShade.enabled = on; pause.enabled = on; }
        public void Hush() => thoughtGoal = 0f;

        /// <summary>One line of inner monologue; finishes when it has faded.</summary>
        public IEnumerator Think(string text, float seconds)
        {
            thought.text = text; thoughtGoal = 1f;
            yield return new WaitForSeconds(seconds);
            if (thought.text == text) thoughtGoal = 0f;
            yield return new WaitForSeconds(0.35f);
        }

        void Update()
        {
            float dt = Time.deltaTime;
            black.color = new Color(0, 0, 0, Mathf.MoveTowards(black.color.a, blackGoal, blackRate * dt));
            bar = Mathf.MoveTowards(bar, barGoal, dt * 1.2f);
            titleNow = Mathf.MoveTowards(titleNow, titleGoal, dt * 0.8f);
            thoughtNow = Mathf.MoveTowards(thoughtNow, thoughtGoal, dt * 3.5f);
            promptNow = Mathf.MoveTowards(promptNow, Time.time < promptUntil ? 1f : 0f, dt * 2.5f);
            cardNow = Mathf.MoveTowards(cardNow, cardGoal, dt * 0.7f);
            Apply();
        }

        static void Alpha(Text t, float a) { Color c = t.color; c.a = a; t.color = c; }

        void Apply()
        {
            Alpha(title, titleNow); Alpha(tagline, titleNow * 0.75f); Alpha(thought, thoughtNow); Alpha(prompt, promptNow * 0.85f); Alpha(card, cardNow); Alpha(cardNote, Mathf.Clamp01(cardNow * 2f - 1f) * 0.7f);
            float h = Mathf.SmoothStep(0f, 1f, bar) * 0.1f;
            RectTransform a = barTop.rectTransform, b = barBottom.rectTransform;
            a.anchorMin = new Vector2(0, 1f - h); a.anchorMax = Vector2.one; a.offsetMin = a.offsetMax = Vector2.zero;
            b.anchorMin = Vector2.zero; b.anchorMax = new Vector2(1, h); b.offsetMin = b.offsetMax = Vector2.zero;
        }
    }
}
