Shader "Spell/Tracery"
{
    Properties
    {
        [NoScaleOffset] _Field ("Relief", 2D) = "white" {}
        _Tint ("Energy", Vector) = (1,.45,.1,1)
        _Style ("Fire, wave, runes, turbulence", Vector) = (1,0,0,1)
        _Clock ("Front, age, fade, flash", Vector) = (1,0,0,1)
        _Shape ("Height, surface, ward, progress", Vector) = (1,0,0,1)
        _Grid ("Grid", Float) = 1
    }
    SubShader
    {
        Tags { "Queue"="Transparent+12" "DisableBatching"="True" }
        Pass
        {
            Cull Off
            ZWrite Off
            Blend One One
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            sampler2D _Field;
            float4 _Tint,_Clock,_Shape,_Style;
            float _Grid;
            struct Varyings
            {
                float4 clip:SV_POSITION;
                float2 uv:TEXCOORD0;
                float3 local:TEXCOORD1;
                float2 particle:TEXCOORD2;
            };
            Varyings vert(float4 vertex:POSITION,float2 uv:TEXCOORD0,float4 seed:TEXCOORD1)
            {
                Varyings o;
                float3 p=vertex.xyz;
                float life=1;
                if(seed.w>0)
                {
                    float age=_Clock.y;
                    float a=seed.x+.11*sin(age*4+seed.x)*_Style.w;
                    float3 v=float3(cos(a),(_Shape.y>.5 ? .18+.94*seed.z : 2*seed.z-1),sin(a));
                    v=normalize(v);
                    v.y*=_Shape.x;
                    float t=saturate(_Clock.w*_Clock.w*.04+_Shape.w+_Clock.z*.45);
                    float radius=_Clock.x*(.52+.45*seed.y);
                    p=v*radius;
                    p.y-=.53*t*t*(_Clock.z+.15)*_Shape.x;
                    float3 eye=ObjSpaceViewDir(float4(p,1));
                    float3 side=normalize(cross(v,eye)+1e-5);
                    p+=v*(uv.y-1)*(.012+.048*seed.w)*_Clock.x+side*uv.x*(.002+.008*seed.y);
                    life=(.38+.62*seed.y)*saturate((1-_Clock.z)*2-seed.z)*smoothstep(0,.14,_Clock.x);
                }
                o.clip=UnityObjectToClipPos(float4(p,1));
                o.uv=uv;
                o.local=p;
                o.particle=float2(seed.w,life);
                return o;
            }
            float stroke(float d,float w)
            {
                return 1-smoothstep(w,w+max(.001,fwidth(d)),abs(d));
            }
            float sigil(float r,float a)
            {
                float turn=a+_Clock.y*.24;
                float cell=turn*(20/6.2831853);
                float index=floor(cell);
                float2 q=float2((frac(cell)-.5)*2,(r-.817)*10);
                float glyph=stroke(q.x,.045)*step(abs(q.y),.72);
                float prong=abs(q.x)*1.14;
                float rising=step(.5,frac(index*.371));
                float twig=lerp(q.y,-q.y,rising);
                glyph=max(glyph,stroke(twig+prong-.54,.061)*step(abs(q.x),.53));
                glyph=max(glyph,stroke(twig-prong+.45,.057)*step(abs(q.x),.53)*step(.3,frac(index*.49)));
                float band=stroke(r-.696,.006)+stroke(r-.95,.005)+stroke(r-.921,.002);
                float tick=stroke(sin(a*64),.10)*step(.95,r)*step(r,.976);
                float angle=a-_Clock.y*.36;
                float star=0;
                [unroll]
                for(int j=0;j<2;j++)
                {
                    float u=frac((angle+j*1.04719755)*.47746483+.5)-.5;
                    star+=stroke(r*cos(u*2.0943951)-.327,.004)*step(r,.654);
                }
                return band+tick+glyph+star+stroke(r-.652,.004)+.15*exp(-abs(r-.82)*9);
            }
            half4 frag(Varyings i):SV_Target
            {
                float fade=1-smoothstep(.04,1,_Clock.z);
                float r=length(i.local.xz)/_Clock.x;
                float3 field=tex2D(_Field,.5+i.local.xz*(.5*_Grid)).rgb;
                // Sparks fly over shadowed ground. Only surface strokes use its visibility.
                bool spark=i.particle.x>0;
                float visible=spark ? 1 : smoothstep(.38,.84,field.b);
                float relief=(dot(field.rg,float2(65280,255))-32768)*(2.0/32767);
                float range=length(float3(i.local.x,spark ? 0 : relief,i.local.z));
                float power=tex2D(_Field,float2(.5+(range-.5)*_Grid,.5)).a;
                float a=atan2(i.local.z,i.local.x+1e-7);
                float light=0;
                float rune=0;
                if(_Style.z>.5) rune=sigil(r,a);
                if(spark)
                {
                    float h=1-abs(i.uv.x);
                    light=h*h*(1+i.uv.y)*i.particle.y*2.6;
                    if(_Shape.y>.5 && i.local.y<relief) light=0;
                }
                else
                {
                    float warble=(sin(a*9+_Clock.y*8)+.5*sin(a*23-_Clock.y*7)+.21*cos(a*55))*_Style.w;
                    float edge=abs(r-.965+.014*warble);
                    float wave=exp(-edge*31)+1.5*stroke(edge,.007);
                    float rim=exp(-abs(r-.8+.019*warble)*48);
                    float streaks=pow(saturate(.58+.42*cos(a*52+warble*2)),8);
                    float rays=streaks*exp(-abs(r-.72)*5);
                    light=(wave+.47*rim+.55*rays)*(_Style.y+.14*_Style.x);
                    light+=rune*_Style.z*1.6;
                    if(_Shape.z>.5) light=wave+.55*rim+stroke(r-.53,.01);
                    light+=exp(-r*r*5)*(.34+_Clock.w);
                    float breakup=smoothstep(.48,.98,_Clock.z)*smoothstep(.42,.98,r);
                    light*=1-breakup*smoothstep(-.8,.7,sin(a*17+r*31)+.65*cos(a*43-r*14));
                }
                float envelope=visible*fade*(1-smoothstep(.985,1,range/_Clock.x));
                float l=light*envelope*lerp(.42,1,power)*_Tint.a;
                float3 col=lerp(_Tint.rgb,1,saturate(l*.48))*(1-exp(-l*1.8));
                return half4(col,0);
            }
            ENDCG
        }
    }
}
