Shader "Spell/Blast"
{
    Properties
    {
        [NoScaleOffset] _Noise ("Turbulence", 3D) = "white" {}
        [NoScaleOffset] _Field ("Relief", 2D) = "white" {}
        _Tint ("Energy", Vector) = (1,.45,.1,1)
        _Style ("Fire, wave, runes, turbulence", Vector) = (1,0,0,1)
        _Clock ("Front, age, fade, flash", Vector) = (1,0,0,1)
        _Shape ("Height, surface, ward, progress", Vector) = (1,0,0,1)
        _Samples ("Samples", Float) = 24
        _Grid ("Grid", Float) = 1
    }
    SubShader
    {
        Tags { "Queue"="Transparent+11" "RenderType"="Transparent" "DisableBatching"="True" }
        Pass
        {
            Cull Front
            ZWrite Off
            Blend One OneMinusSrcAlpha
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            sampler3D _Noise;
            sampler2D _Field;
            float4 _Tint, _Clock, _Shape, _Style;
            float _Samples, _Grid;
            struct Varyings
            {
                float4 clip : SV_POSITION;
                float3 exitPoint : TEXCOORD0;
                float3 direction : TEXCOORD1;
            };
            Varyings vert(float4 vertex:POSITION)
            {
                Varyings o;
                o.clip=UnityObjectToClipPos(vertex);
                o.exitPoint=vertex.xyz;
                float3 ray=lerp(mul(unity_ObjectToWorld,vertex).xyz-_WorldSpaceCameraPos,
                    -UNITY_MATRIX_V[2].xyz,unity_OrthoParams.w);
                o.direction=mul((float3x3)unity_WorldToObject,ray);
                return o;
            }
            float3 noiseField(float3 p)
            {
                return tex3Dlod(_Noise,float4(p/64,0)).rgb*2-1;
            }
            half4 frag(Varyings i,out float depth:SV_Depth):SV_Target
            {
                float3 dir=normalize(i.direction);
                float3 dist=abs(i.exitPoint-(.5-step(0,dir)))/max(1e-6,abs(dir));
                float travel=min(dist.x,min(dist.y,dist.z));
                float3 eye=mul(unity_WorldToObject,float4(_WorldSpaceCameraPos,1)).xyz;
                if(unity_OrthoParams.w<.5) travel=min(travel,length(i.exitPoint-eye));
                float3 origin=i.exitPoint-dir*travel;
                float3 span=float3(1,_Shape.x,1)*(2.04*_Clock.x);
                float age=_Clock.y, fade=_Clock.z;
                float steps=_Samples, dt=travel/steps;
                float jitter=.28+.44*frac(52.982*frac(dot(i.clip.xy,float2(.06711056,.00583715))));
                float first=travel, trans=1;
                float3 energy=0;
                float3 hot=lerp(_Tint.rgb,1,.52);
                float fire=_Style.x*(1-_Shape.z);
                float wave=max(_Style.y,_Shape.z);
                float arcane=_Style.z*(1-_Shape.z);
                float falloff=1-smoothstep(0,1,fade);
                [loop]
                for(int j=0;j<32;j++)
                {
                    if(j<steps && trans>.012)
                    {
                        float t=(j+jitter)*dt;
                        float3 p=(origin+t*dir)*span;
                        // All samples expand about the impact, even on a slope.
                        float3 q=float3(p.x,p.y/_Shape.x,p.z);
                        float r=length(q)/_Clock.x;
                        if(r>=1) continue;
                        float visible=1;
                        if(_Shape.y>.5)
                        {
                            float2 field=tex2Dlod(_Field,float4(.5+p.xz*(.5*_Grid),0,0)).rg;
                            float floorY=(dot(field,float2(65280,255))-32768)*(2.0/32767);
                            visible=smoothstep(-.012,.01,p.y-floorY);
                        }
                        if(visible>0)
                        {
                            float3 z=q*(2.2+1.6*_Clock.x)/_Clock.x;
                            z.y-=age*1.6;
                            float3 wind=noiseField(z+float3(6,17,23));
                            float3 n=noiseField(z*2.35+wind*.83+age*.68);
                            float fine=noiseField(z*5.2+n*1.2-age).r;
                            float grain=(.48*wind.g+.33*n.r+.19*fine)*_Style.w;
                            float f=r+.36*grain;
                            float power=tex2Dlod(_Field,float4(.5+(min(1,r*_Clock.x)-.5)*_Grid,.5,0,0)).a;
                            float fringe=(1-smoothstep(.91,1,r))*visible;
                            float erosion=smoothstep(-.06,.12,1-r-.13*grain-.82*fade);
                            float core=exp(-r*r*9)*(1-.83*_Shape.w);
                            float flame=fire*smoothstep(.0,.14,.83-f-.19*fade)
                                *(.13+.87*smoothstep(-.29,.34,grain))*erosion;
                            float curls=fire*exp(-abs(f-.67+.18*fade)*24)*(.8+.55*fine);
                            float band=abs(r-.86+.075*grain);
                            float veil=exp(-band*(19+8*fade))*(wave+.24*arcane);
                            float ripple=exp(-abs(f-.54)*32)*(.35*wave+.15*fire);
                            float veins=exp(-abs(grain+.08)*21)*veil;
                            float column=arcane*exp(-dot(q.xz,q.xz)*42)*(.55+.35*wind.g);
                            // A crown of rising light above the glyphs also
                            // identifies a runic burst from a player's low eye.
                            if(arcane>.5)
                            {
                                float angle=atan2(q.z,q.x+1e-6)+.24*age;
                                float rays=pow(saturate(cos(10*angle)),10);
                                column+=rays*exp(-abs(length(q.xz)/_Clock.x-.72)*26)
                                    *saturate(1.3-abs(q.y)*2)*3;
                            }
                            float density=core*(1.9+_Clock.w)+flame*1.68+curls+veil*.63+ripple+column;
                            float a=1-exp(-dt*8.6*density*fringe*power*falloff*erosion);
                            float brightness=saturate(core*1.8+.28+grain*1.14+.27*curls+.28*veil+.55*veins
                                +.22*_Clock.w-.3*r-.2*fade);
                            float3 color=lerp(pow(_Tint.rgb,3)*.65,_Tint.rgb*3,brightness);
                            color=lerp(color,hot*4.8,smoothstep(.5,.91,brightness));
                            energy+=trans*(color*a+dt*fringe*falloff*power*erosion*(veins*19+veil*2.4)*hot);
                            if(a>.003) first=min(first,t);
                            trans*=1-a;
                        }
                    }
                }
                float3 pos=origin+dir*min(first,clamp(-dot(origin,dir),0,travel));
                float4 hit=UnityObjectToClipPos(float4(pos,1));
                depth=hit.z/max(hit.w,1e-5);
                #if defined(SHADER_API_GLCORE) || defined(SHADER_API_GLES3) || defined(SHADER_API_GLES)
                    depth=depth*.5+.5;
                #endif
                depth=saturate(depth);
                float visibility=unity_OrthoParams.w>.5 ? 1 : lerp(.35,1,smoothstep(.1,.8,length(eye)));
                float3 c=1-exp(-energy*_Tint.a*1.3);
                #ifdef UNITY_COLORSPACE_GAMMA
                    c=pow(saturate(c),.56);
                #endif
                return half4(c,(1-trans)*saturate(_Tint.a))*visibility;
            }
            ENDCG
        }
    }
}
