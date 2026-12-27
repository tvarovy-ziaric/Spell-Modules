Shader "Spell/VolumetricFire"
{
    Properties
    {
        [NoScaleOffset] _Noise ("Periodic turbulence", 3D) = "white" {}
        _Tint ("Flame colour", Vector) = (1, .396, .102, 1)
        _Span ("Volume size", Vector) = (3.87, 2.4, 2.08, 0)
        _Center ("Volume center", Vector) = (-.935, .17, 0, 0)
        _Phase ("Time, burst, wake, fade", Vector) = (0, 0, 1, 1)
        _Samples ("Samples", Float) = 40
        _Swirl ("Swirl", Float) = 0
        _Effect ("Flame and halo", Float) = 1
        _WakeStretch ("Wake length", Float) = 1
    }

    SubShader
    {
        Tags { "Queue"="Transparent+10" "RenderType"="Transparent" "DisableBatching"="True" }
        Pass
        {
            // Trace once from the exit face, including when the camera is inside.
            Cull Front
            ZWrite Off
            Blend One OneMinusSrcAlpha
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            sampler3D _Noise;
            float3 _Span, _Center, _Tint;
            float4 _Phase;
            float _Samples, _Swirl, _Effect, _WakeStretch;

            struct Varyings
            {
                float4 clip : SV_POSITION;
                float3 exitPoint : TEXCOORD0;
                float3 direction : TEXCOORD1;
            };

            Varyings vert(float4 vertex : POSITION)
            {
                Varyings o;
                o.clip = UnityObjectToClipPos(vertex);
                o.exitPoint = vertex.xyz * _Span + _Center;
                float3 forward = -UNITY_MATRIX_V[2].xyz;
                float3 ray = lerp(mul(unity_ObjectToWorld, vertex).xyz - _WorldSpaceCameraPos,
                                  forward, unity_OrthoParams.w);
                o.direction = mul((float3x3)unity_WorldToObject, ray) * _Span;
                return o;
            }

            float3 turbulence(float3 p)
            {
                return tex3Dlod(_Noise, float4(p / 64.0, 0)).rgb * 2 - 1;
            }

            float density(float3 p, float wake)
            {
                float time = _Phase.x;
                float3 q = p;
                q.x = q.x * .75 + time * 1.95;
                float2 bend = float2(-.088 * wake * wake, .08 * sin(4 * q.x) * wake);
                q.yz += bend;
                float3 n = turbulence(q * 2.7);
                q += n * .165;
                q.y += .13 * sin(q.x * 5 + q.z * 3 + n.z + .5 * time) * (.4 + wake * .35);
                q.z += .105 * cos(q.x * 5 + q.y * 3 + n.y);
                q.yz += _Swirl * .16 * sin(q.x * 6 + time + float2(0, 1.57));
                float3 f = q * float3(3.8, 6.6, 6.6);
                f.x += time * .85;
                float t = turbulence(f).r + .53 * turbulence(f * 2.13 - time * .42).r
                        + .245 * turbulence(f * 4.21).r;
                if (_Samples > 24) t += .13 * turbulence(f * 8.46).r;

                float3 b = p + float3(0, bend) + n * (.095 + .085 * wake);
                b.x = lerp(b.x, max(0, b.x), _Phase.z);
                float envelope = .52 - .128 * wake - .052 * wake * wake;
                float r = envelope - length(b) + (.148 + .058 * wake) * t + .105 * n.x;
                // A sphere of radius .5 in diameter units. Keep the turbulence
                // inside it, with a thin luminous edge at the physical surface.
                float inside = .5 - length(p);
                float core = inside * 1.35 + .085 + (.096 * t + .115 * n.y)
                           * lerp(.28,1,smoothstep(0,.16,inside));
                float flame = r * .88 + .045 - .051 * wake + .085 * (_Effect - 1) * smoothstep(.1,.6,wake);
                flame *= 1 - smoothstep(2.24,2.84,wake);
                return max(core, flame);
            }

            half4 frag(Varyings i, out float depth : SV_Depth) : SV_Target
            {
                // Both perspective and orthographic rays are expressed in flame units.
                float3 dir = normalize(i.direction);
                // A centre pixel can have a zero direction component. sign(0)
                // would place that slab on the axis and erase the whole ray.
                float3 startFace = _Center + (.5 - step(0,dir)) * _Span;
                float3 distances = abs(i.exitPoint - startFace) / max(abs(dir), 1e-6);
                distances = lerp(1e6,distances,step(1e-6,abs(dir)));
                float travel = min(distances.x, min(distances.y, distances.z));
                float3 eye = mul(unity_WorldToObject, float4(_WorldSpaceCameraPos,1)).xyz * _Span + _Center;
                if (unity_OrthoParams.w < .5)
                    travel = min(travel, length(i.exitPoint - eye));
                float3 origin = i.exitPoint - dir * travel;
                // Keep a close pass manageable when the volume fills the entire view.
                float eyeDistance = length(eye);
                float closeUp = unity_OrthoParams.w < .5 ? 1 - smoothstep(1.0, 3.2, eyeDistance) : 0;
                float steps = floor(lerp(_Samples, min(16.0, _Samples), closeUp));
                float dt = travel / steps;
                float jitter = .4 + .2 * frac(52.982 * frac(dot(i.clip.xy, float2(.06711056,.00583715))));
                float3 sum = 0;
                float trans = 1;
                float surface = travel;
                float3 warm = _Tint * _Tint * _Tint;
                // Lift the cyan edge only for cool flames with the existing noise samples.
                warm.g += .18 * max(0, _Tint.b - _Tint.r);
                // Use a fixed loop bound and one exit path for each iteration. Some
                // GLES compilers lose the accumulated light with nested continue/break.
                [loop]
                for (int j = 0; j < 44; ++j)
                {
                    if (j < steps && trans >= .008)
                    {
                        float3 p = origin + dir * ((j + jitter) * dt);
                        p.x += min(0, p.x + .5) * (1 / _WakeStretch - 1) * _Phase.z;
                        float w = max(0, -p.x) * _Phase.z;
                        float3 bound = float3(p.x + w, p.y - .088*w*w, p.z);
                        float radius = 1.02 - .085*w;
                        if (dot(bound,bound) <= radius*radius)
                        {
                            float d = density(p,w);
                            float filament = exp(-abs(d - .138) * (steps <= 24 ? 19.0 : 32.0));
                            float h = smoothstep(.05,.46,d);
                            float a = 1 - exp(-dt * 1.23 * (.35 + 6*h + 4.5*filament) * smoothstep(.015,.14,d));
                            float fringe = smoothstep(.49,.65,length(p)) * (1 - smoothstep(.12,.65,w));
                            a *= 1 - fringe * (.99 - .09 * _Effect);
                            if (a > .01) surface = min(surface,(j + jitter) * dt);
                            h += .52 * filament;
                            float3 c = lerp(.58 * warm * warm, 2.1 * warm, smoothstep(0,.48,h));
                            c = lerp(c, 4.1 * _Tint * sqrt(_Tint), smoothstep(.35,.76,h));
                            c = lerp(c, 1.35 + 4.15 * _Tint, smoothstep(.71,1,h));
                            sum += trans * a * c;
                            trans *= 1 - a;
                        }
                    }
                }
                // Test the first visible flame against the field, not the back
                // of a giant proxy box that can already be underground.
                float closest = clamp(-dot(origin,dir), 0, travel);
                float3 hit = origin + dir * (surface < travel ? surface : closest);
                float4 clipHit = UnityObjectToClipPos(float4((hit - _Center) / _Span, 1));
                depth = clipHit.z / clipHit.w;
                #if defined(SHADER_API_GLCORE) || defined(SHADER_API_GLES3) || defined(SHADER_API_GLES)
                    depth = depth * .5 + .5;
                #endif
                depth = saturate(depth);
                float r = length(origin + dir * closest);
                float halo = .36 * _Effect * exp(-4.3*r) * (1 - smoothstep(.15,.99,r));
                float3 emission = 1 - exp(-sum * 1.05 - halo * _Tint * _Tint);
                #ifdef UNITY_COLORSPACE_GAMMA
                    emission = pow(saturate(emission), .48);
                #endif
                float opacity = 1 - trans * trans * (1 - halo);
                // A projectile starts at the player's aim point. Avoid a full-screen flash there.
                float visibility = unity_OrthoParams.w > .5 ? 1 : smoothstep(.5, 1.6, eyeDistance);
                return half4(emission, opacity) * (_Phase.w * visibility);
            }
            ENDCG
        }
    }
}
