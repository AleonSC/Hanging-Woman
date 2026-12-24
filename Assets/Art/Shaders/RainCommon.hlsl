#ifndef HW_RAIN_COMMON
#define HW_RAIN_COMMON

// Set by RainField.cs
#define HW_LAMPS 16
float4 _HWLampPos[HW_LAMPS];      // xyz, 1 / range^2
float4 _HWLampColor[HW_LAMPS];    // rgb * intensity
float4 _HWTorchPos;               // xyz, intensity
float4 _HWTorchDir;               // xyz, cos(half angle)
float4 _HWUmbrella;               // canopy centre, radius (0 = none)
#define HW_ROOFS 3
float4 _HWRoofMin[HW_ROOFS];      // dry boxes: shop floors, the mart
float4 _HWRoofMax[HW_ROOFS];
float _HWRainTime;
float _HWRainAmount;

float HWOpenSky(float3 p)
{
    float2 d = p.xz - _HWUmbrella.xz;
    float r = _HWUmbrella.w;
    float dry = (p.y < _HWUmbrella.y + 0.12 && dot(d, d) < r * r) ? 1.0 : 0.0;
    float open = 1.0 - dry;
    for (int i = 0; i < HW_ROOFS; i++)
    {
        float3 a = step(_HWRoofMin[i].xyz, p) * step(p, _HWRoofMax[i].xyz);
        open *= 1.0 - a.x * a.y * a.z;
    }
    return open;
}

float3 HWRainLight(float3 p)
{
    float3 sum = 0;
    for (int i = 0; i < HW_LAMPS; i++)
    {
        float3 d = _HWLampPos[i].xyz - p;
        float m = dot(d, d);
        float fade = saturate(1.0 - m * _HWLampPos[i].w);
        sum += _HWLampColor[i].rgb * (fade * fade / (m + 0.4));
    }
    float3 t = p - _HWTorchPos.xyz;
    float dist = max(length(t), 0.2);
    float cone = saturate((dot(t / dist, _HWTorchDir.xyz) - _HWTorchDir.w) / max(1.0 - _HWTorchDir.w, 0.01));
    return sum + _HWTorchPos.w * cone / (dist * dist + 0.5);
}
#endif
