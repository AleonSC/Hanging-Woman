// Little crowns where drops land. Positions re-roll every cycle from a hash, so nothing is simulated on the CPU.
Shader "HW/RainSplash"
{
    Properties
    {
        _Area ("Area", Float) = 16
        _Rate ("Rate", Float) = 3.2
        _Size ("Size", Float) = 0.055
        _Ambient ("Ambient", Color) = (0.190, 0.215, 0.259, 1)
        _LightGain ("Lamp gain", Float) = 0.09
        _Opacity ("Opacity", Range(0, 1)) = 0.55
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent+5" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" }
            Blend One OneMinusSrcAlpha
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma target 3.5
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "RainCommon.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float4 _Ambient;
                float _Area;
                float _Rate;
                float _Size;
                float _LightGain;
                float _Opacity;
            CBUFFER_END

            struct Attributes { float3 seed : POSITION; float2 corner : TEXCOORD0; float2 vary : TEXCOORD1; };
            struct Varyings { float4 positionCS : SV_POSITION; float3 uvLife : TEXCOORD0; half4 color : TEXCOORD1; };

            float2 Hash(float2 p)
            {
                float3 q = frac(float3(p.xyx) * float3(0.1031, 0.1030, 0.0973));
                q += dot(q, q.yzx + 33.33);
                return frac((q.xx + q.yz) * q.zy);
            }

            Varyings Vert(Attributes v)
            {
                Varyings o;
                float3 cam = _WorldSpaceCameraPos;
                float clock = _HWRainTime * _Rate * lerp(0.7, 1.3, v.vary.x) + v.seed.y * 17.0;
                float life = frac(clock);
                float2 h = Hash(v.seed.xz * 511.0 + floor(clock) * 0.731);
                float2 xz = cam.xz + (frac(h - cam.xz / _Area) - 0.5) * _Area;
                float road = step(xz.x, 0.0) * step(-9.0, xz.x);     // the road sits 15 cm below the pavement
                float3 centre = float3(xz.x, road * -0.148 + 0.004, xz.y);

                float3 view = centre - cam;
                float dist = max(length(view), 0.001);
                float3 side = normalize(cross(view / dist, float3(0, 1, 0)) + float3(1e-5, 0, 0));
                float size = _Size * lerp(0.5, 1.2, v.vary.y) * (0.45 + 0.75 * life);
                float3 ws = centre + side * (v.corner.x * size) + float3(0, 1, 0) * (v.corner.y * size * 0.9);

                float a = _Opacity * (1 - life) * HWOpenSky(centre) * saturate((_Area * 0.5 - dist) * 0.4) * saturate(dist - 0.6) * _HWRainAmount;
                float3 light = _Ambient.rgb + HWRainLight(centre + float3(0, 0.05, 0)) * _LightGain;
                o.color = half4(light * a, a * 0.15);
                o.uvLife = float3(v.corner, life);
                o.positionCS = a > 0.0005 ? TransformWorldToHClip(ws) : float4(0, 0, -1, 0);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float x = i.uvLife.x, y = i.uvLife.y, t = i.uvLife.z;
                float lip = 0.25 + 0.65 * abs(x) * abs(x);           // a crown: two arms that spread and fall
                float arm = saturate(1 - abs(y - lip * (0.4 + 1.6 * t * (1 - t) * 2)) * 7) * saturate((1 - abs(x)) * 4);
                float core = saturate(1 - length(float2(x * 3, y * 1.6))) * saturate(1 - t * 3);
                return i.color * saturate(arm * 0.8 + core);
            }
            ENDHLSL
        }
    }
}
