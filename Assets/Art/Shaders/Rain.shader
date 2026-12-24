// Rain streaks. Every quad lives in a box that wraps round the camera; the vertex shader animates it,
// hides it under the umbrella or a roof, and lights it from the nearest lamps so rain glows under street lights.
Shader "HW/Rain"
{
    Properties
    {
        _Box ("Box size", Vector) = (18, 11, 18, 0)
        _Velocity ("Velocity", Vector) = (0.7, -10.5, 0.4, 0)
        _Length ("Streak length", Float) = 0.42
        _Width ("Streak width", Float) = 0.0035
        _Ambient ("Ambient", Color) = (0.190, 0.215, 0.259, 1)
        _LightGain ("Lamp gain", Float) = 0.05
        _Opacity ("Opacity", Range(0, 1)) = 0.35
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent+10" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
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
                float4 _Box;
                float4 _Velocity;
                float4 _Ambient;
                float _Length;
                float _Width;
                float _LightGain;
                float _Opacity;
            CBUFFER_END

            struct Attributes { float3 seed : POSITION; float2 corner : TEXCOORD0; float2 vary : TEXCOORD1; };
            struct Varyings { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; half4 color : TEXCOORD1; };

            Varyings Vert(Attributes v)
            {
                Varyings o;
                float3 cam = _WorldSpaceCameraPos;
                float3 vel = _Velocity.xyz * lerp(0.85, 1.2, v.vary.x);
                float3 cell = frac(v.seed + (vel * _HWRainTime - cam) / _Box.xyz) - 0.5;
                float3 centre = cam + cell * _Box.xyz;

                float3 along = normalize(vel);
                float3 view = centre - cam;
                float dist = max(length(view), 0.001);
                float3 side = normalize(cross(view / dist, along) + float3(1e-5, 0, 0));
                float width = max(_Width, dist * 0.0007);           // never thinner than about a pixel
                float len = _Length * lerp(0.6, 1.3, v.vary.y);
                float3 ws = centre + side * (v.corner.x * width) + along * (v.corner.y * len);

                float edge = saturate((0.5 - max(abs(cell.x), abs(cell.z))) * 6.0) * saturate((dist - 0.25) * 2.5);
                float cover = HWOpenSky(centre) * HWOpenSky(centre + along * len);
                float3 light = _Ambient.rgb + HWRainLight(centre) * _LightGain;
                float a = _Opacity * edge * cover * saturate(_Width * 1.6 / width) * _HWRainAmount;
                o.color = half4(light * a, a * 0.12);
                o.uv = v.corner;
                o.positionCS = a > 0.0005 ? TransformWorldToHClip(ws) : float4(0, 0, -1, 0);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                half x = 1 - abs(i.uv.x);
                half y = saturate(i.uv.y * 6) * saturate((1 - i.uv.y) * 1.5);
                return i.color * (x * y);
            }
            ENDHLSL
        }
    }
}
