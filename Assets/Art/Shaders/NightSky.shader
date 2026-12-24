// Low storm cloud over a city. _Flash is driven by StormSky.cs; the sheet lightning blooms round _FlashDir.
Shader "HW/NightSky"
{
    Properties
    {
        _Zenith ("Zenith", Color) = (0.100, 0.122, 0.158, 1)
        _Cloud ("Cloud", Color) = (0.174, 0.193, 0.229, 1)
        _Glow ("City glow", Color) = (0.247, 0.202, 0.167, 1)
        _FlashColor ("Flash", Color) = (0.77, 0.83, 0.98, 1)
        _FlashDir ("Flash direction", Vector) = (0.1, 1, 0.1, 0)
        _Flash ("Flash amount", Range(0, 2)) = 0
        _Drift ("Drift", Float) = 0.012
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "Queue" = "Background" "RenderType" = "Background" "PreviewType" = "Skybox" }
        Pass
        {
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma target 3.5
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float4 _Zenith, _Cloud, _Glow, _FlashColor, _FlashDir;
                float _Flash;
                float _Drift;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; };
            struct Varyings { float4 positionCS : SV_POSITION; float3 dir : TEXCOORD0; };

            Varyings Vert(Attributes v)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(v.positionOS.xyz);
                o.dir = v.positionOS.xyz;
                return o;
            }

            float Hash(float2 p) { p = frac(p * float2(123.34, 456.21)); p += dot(p, p + 45.32); return frac(p.x * p.y); }
            float Noise(float2 p)
            {
                float2 i = floor(p), f = frac(p);
                f = f * f * (3 - 2 * f);
                return lerp(lerp(Hash(i), Hash(i + float2(1, 0)), f.x), lerp(Hash(i + float2(0, 1)), Hash(i + float2(1, 1)), f.x), f.y);
            }
            float Fbm(float2 p)
            {
                float s = 0, a = 0.5;
                for (int k = 0; k < 5; k++) { s += a * Noise(p); p = p * 2.03 + 17.1; a *= 0.5; }
                return s;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float3 d = normalize(i.dir);
                float up = saturate(d.y);
                float2 uv = d.xz / (up + 0.18) * 1.4 + _Time.y * _Drift;
                float n = Fbm(uv + Fbm(uv * 0.7) * 0.8);
                float cloud = smoothstep(0.32, 0.78, n);
                float3 c = lerp(_Zenith.rgb, _Cloud.rgb, cloud);
                c += _Glow.rgb * exp(-up * 5.5) * (0.6 + 0.6 * n);
                float near = saturate(dot(d, normalize(_FlashDir.xyz)));
                c += _FlashColor.rgb * _Flash * (0.12 + 0.88 * pow(near, 5)) * (0.25 + 1.1 * cloud * n);
                return half4(c, 1);
            }
            ENDHLSL
        }
    }
}
