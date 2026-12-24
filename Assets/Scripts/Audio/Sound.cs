using System.Collections.Generic;
using UnityEngine;

namespace HangingWoman
{
    /// <summary>Plays clips by file name. A name ending in "_" picks one of its numbered variants.</summary>
    public class Sound : MonoBehaviour
    {
        public AudioClip[] clips;

        static Sound instance;
        readonly Dictionary<string, List<AudioClip>> byName = new Dictionary<string, List<AudioClip>>();
        readonly Dictionary<string, int> lastPick = new Dictionary<string, int>();
        readonly List<AudioSource> pool = new List<AudioSource>();
        int next;

        void Awake()
        {
            instance = this;
            foreach (AudioClip c in clips)
            {
                if (c == null) continue;
                Add(c.name, c);
                int cut = c.name.LastIndexOf('_');
                if (cut > 0 && char.IsDigit(c.name[c.name.Length - 1])) Add(c.name.Substring(0, cut + 1), c);
            }
            for (int i = 0; i < 28; i++) pool.Add(NewSource("Voice " + i, transform));
        }

        void OnDestroy() { if (instance == this) instance = null; }

        void Add(string key, AudioClip c)
        {
            if (!byName.TryGetValue(key, out List<AudioClip> list)) byName[key] = list = new List<AudioClip>();
            list.Add(c);
        }

        static AudioSource NewSource(string label, Transform parent)
        {
            var go = new GameObject(label);
            go.transform.SetParent(parent, false);
            var s = go.AddComponent<AudioSource>();
            s.playOnAwake = false;
            s.dopplerLevel = 0f;
            s.rolloffMode = AudioRolloffMode.Linear;
            s.minDistance = 1.2f;
            return s;
        }

        AudioClip Pick(string key)
        {
            if (!byName.TryGetValue(key, out List<AudioClip> list)) { Debug.LogWarning("No sound called " + key); return null; }
            int i = Random.Range(0, list.Count);
            if (list.Count > 1 && lastPick.TryGetValue(key, out int last) && last == i) i = (i + 1) % list.Count;
            lastPick[key] = i;
            return list[i];
        }

        AudioSource Free()
        {
            for (int i = 0; i < pool.Count; i++)
            {
                next = (next + 1) % pool.Count;
                if (!pool[next].isPlaying) return pool[next];
            }
            next = (next + 1) % pool.Count;                          // everything busy: take the oldest
            return pool[next];
        }

        static AudioSource Play(string name, Vector3 position, float spatial, float volume, float pitch, float range, float delay)
        {
            if (instance == null) return null;
            AudioClip clip = instance.Pick(name);
            if (clip == null) return null;
            AudioSource s = instance.Free();
            s.Stop();
            s.transform.position = position;
            s.clip = clip; s.loop = false; s.volume = volume; s.pitch = pitch; s.spatialBlend = spatial; s.maxDistance = range;
            if (delay > 0f) s.PlayDelayed(delay); else s.Play();
            return s;
        }

        public static AudioSource At(string name, Vector3 position, float volume = 1f, float pitch = 1f, float range = 26f, float delay = 0f) => Play(name, position, 1f, volume, pitch, range, delay);
        public static AudioSource Flat(string name, float volume = 1f, float pitch = 1f, float delay = 0f) => Play(name, Vector3.zero, 0f, volume, pitch, 500f, delay);

        /// <summary>A looping source, silent until its volume is raised. Without a parent it plays in 2D.</summary>
        public static AudioSource Loop(string name, Transform on = null, float volume = 0f, float range = 18f)
        {
            if (instance == null) return null;
            AudioClip clip = instance.Pick(name);
            if (clip == null) return null;
            AudioSource s = NewSource("Loop " + name, on != null ? on : instance.transform);
            s.clip = clip; s.loop = true; s.volume = volume; s.spatialBlend = on != null ? 1f : 0f; s.maxDistance = range;
            s.time = Random.value * clip.length * 0.9f;
            s.Play();
            return s;
        }

        public static void Ease(AudioSource s, float volume, float perSecond)
        {
            if (s != null) s.volume = Mathf.MoveTowards(s.volume, volume, perSecond * Time.deltaTime);
        }
    }
}
