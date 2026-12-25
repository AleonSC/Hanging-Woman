using System.IO;
using UnityEditor;
using UnityEngine;

namespace HangingWoman.EditorTools
{
    /// <summary>Import settings for everything Blender and the texture/audio scripts write, so nothing needs setting by hand.</summary>
    public class ArtImport : AssetPostprocessor
    {
        const string Art = "Assets/Art/";
        public override uint GetVersion() => 4;

        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith(Art)) return;
            var t = (TextureImporter)assetImporter;
            string n = Path.GetFileNameWithoutExtension(assetPath);
            bool ripple = n.StartsWith("T_Ripple_"), normal = ripple || n.EndsWith("_N"), phone = n.StartsWith("T_Phone_"), cutout = n == "T_Hair" || n == "T_Dress";
            t.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
            t.sRGBTexture = !normal;
            t.maxTextureSize = phone ? 4096 : 2048;
            t.mipmapEnabled = true;
            t.anisoLevel = 8;
            t.textureCompression = ripple || phone ? TextureImporterCompression.CompressedHQ : TextureImporterCompression.Compressed;
            t.wrapMode = n.StartsWith("T_Sign_") || n.StartsWith("T_Neon_") || (n.StartsWith("T_Interior_") && n != "T_Interior_Mart") || (phone && n != "T_Phone_Feed") ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
            if (cutout) { t.alphaIsTransparency = true; t.mipMapsPreserveCoverage = true; t.alphaTestReferenceValue = 0.45f; }
            if (n == "T_Blood") t.alphaIsTransparency = true;
        }

        void OnPreprocessModel()
        {
            if (!assetPath.StartsWith(Art)) return;
            var m = (ModelImporter)assetImporter;
            m.globalScale = 1f; m.useFileScale = true; m.bakeAxisConversion = false;
            m.importAnimation = false; m.importBlendShapes = false; m.importCameras = false; m.importLights = false; m.importVisibility = false; m.importConstraints = false;
            m.preserveHierarchy = true; m.optimizeGameObjects = false; m.addCollider = false;
            m.isReadable = true; m.meshCompression = ModelImporterMeshCompression.Off;
            m.importNormals = ModelImporterNormals.Import; m.importTangents = ModelImporterTangents.CalculateMikk;
            m.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            m.animationType = assetPath.EndsWith("HangingWoman.fbx") ? ModelImporterAnimationType.Generic : ModelImporterAnimationType.None;
            m.avatarSetup = ModelImporterAvatarSetup.NoAvatar;
        }

        void OnPreprocessAudio()
        {
            if (!assetPath.StartsWith(Art)) return;
            var a = (AudioImporter)assetImporter;
            bool longer = assetPath.EndsWith(".ogg");
            AudioImporterSampleSettings s = a.defaultSampleSettings;
            s.loadType = longer ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
            s.compressionFormat = longer ? AudioCompressionFormat.Vorbis : AudioCompressionFormat.ADPCM;
            s.quality = 0.8f;
            s.preloadAudioData = true;
            a.defaultSampleSettings = s;
            a.loadInBackground = false;
        }
    }
}
