"""Who each of the 24 is. Lengths in millimetres on a girl's head (a boy's is 1.16 times larger), shares as factors. 0 or 1: as it was.

jaw: each side of the jaw angle outwards. bone: each cheekbone outwards. temple: each temple outwards. cheek: soft cheek fuller. hollow: the place below the cheekbone filled.
long: length of the face below the eyes. chin: width of the chin. chinout: chin forwards. chinup: chin shorter.
nose: width of the wings. bridge: height of the bridge. tip: tip forwards. noseup: tip and wings up.
mouth: width. lips: fullness. lipout: both lips forwards. mouthup: mouth up.
apart: each eye outwards. eye: size. tilt: outer corners up, degrees. open: upper lids up, share of a blink. ridge: bone above the eyes forwards. brow: forehead rounder.
smile: what stays in the face at rest; the page adds 0.1 to 0.55. Below 0: a mouth that rests."""
from collections import defaultdict
BASE = dict(jaw=0, bone=0, temple=0, cheek=0, hollow=0, long=1., chin=1., chinout=0, chinup=0, nose=1., bridge=0, tip=0, noseup=0, mouth=1., lips=1., lipout=0, mouthup=0, apart=0, eye=1., tilt=0, open=0, teeth=0, ridge=0, brow=0, smile=None)
DROP = dict(f=.0135, m=.005)          # the head sits lower on the neck, in metres
LOOKS = {
 # chinita, round and soft, small nose, small full mouth
 'f1': dict(jaw=-0.2, bone=-0.8, cheek=1.8, hollow=1.8, long=1.0, chin=1.02, chinup=0.5, nose=.90, bridge=-1.2, tip=-1.2, noseup=1.5, mouth=0.94, lips=1.10, apart=.5, eye=0.96, tilt=4, smile=0.55),
 # deep brown, oval with high cheekbones, broad nose, full lips, rests
 'f2': dict(jaw=-2.8, bone=0.8, cheek=1.2, hollow=1.5, long=1.03, chin=.92, nose=0.97, bridge=-.5, mouth=1.02, lips=1.22, lipout=.8, eye=1.02, tilt=3, open=0, smile=-0.05),
 # mestiza, long oval, narrow nose with a higher bridge, large eyes
 'f3': dict(jaw=-2.0, bone=-1.0, cheek=1.0, hollow=2.0, long=1.03, chin=.90, nose=.87, bridge=1.4, tip=.8, mouth=.98, lips=1.08, eye=1.02, apart=-.4, tilt=1, open=0.0, smile=.40),
 # chinita, heart shape: wide cheekbones, small pointed chin, small mouth, rests
 'f4': dict(jaw=-3.6, bone=-1.5, temple=-1.5, cheek=0.9, hollow=0.8, long=1.03, chin=0.86, chinup=0, nose=0.95, bridge=-.8, tip=-.8, noseup=0.4, mouth=0.93, lips=1.06, apart=.7, eye=0.97, tilt=6, smile=-.12),
 # brown, short round face, button nose, smiles with the cheeks
 'f5': dict(jaw=0.8, bone=0.8, cheek=2.2, hollow=2.4, long=0.98, chin=1.06, chinup=0.8, nose=1.03, bridge=-1.6, tip=-1.5, noseup=1.4, mouth=1.03, lips=1.08, eye=1.0, tilt=0, smile=0.62),
 # mestiza with glasses, slim and long, thin nose, small mouth, rests
 'f6': dict(jaw=-3.5, bone=-2.0, temple=-1, cheek=.4, hollow=1.0, long=1.05, chin=.84, chinout=.8, nose=.88, bridge=1.0, mouth=.92, lips=.98, eye=1.00, apart=-.5, tilt=1, open=0, smile=-.05),
 # chinita, soft square face, flat bridge, straight mouth with a small smile
 'f7': dict(jaw=2.5, bone=.5, cheek=2.0, hollow=2.6, long=.97, chin=1.14, nose=.97, bridge=-1.6, tip=-.8, mouth=.96, lips=1.10, apart=.9, eye=.96, tilt=3, open=.05, smile=.30),
 # mestiza, heart shape, high cheekbones, full lips, rests
 'f8': dict(jaw=-3.0, bone=2.0, cheek=1.6, hollow=.5, long=.99, chin=.86, chinout=.8, nose=.93, bridge=.6, tip=.6, mouth=1.02, lips=1.20, lipout=.5, eye=1.0, tilt=5, open=-0.07, smile=0.02),
 # deep brown, baby face: round, short chin, broad small nose, full lips, bright
 'f9': dict(open=-0.04, jaw=-.5, bone=0.8, cheek=1.8, hollow=2.5, long=0.99, chin=.95, chinup=0.6, nose=1.10, bridge=-1.2, tip=-1.8, noseup=1.0, mouth=1.02, lips=1.20, lipout=.8, eye=1.02, apart=.3, tilt=1, smile=0.6),
 # brown, long oval, firm jaw, wide mouth, a light smile
 'f10': dict(jaw=-1.5, bone=-.5, cheek=2.2, hollow=3.2, long=1.02, chin=.98, nose=.91, bridge=.3, noseup=.8, mouth=1.07, lips=1.12, eye=1.05, apart=-.2, tilt=2, open=0, smile=.52),
 # deep brown, broad and short, wide nose, full lips, smiles
 'f11': dict(open=-0.05, jaw=0.5, bone=1.5, temple=1, cheek=1.5, hollow=2.2, long=0.99, chin=1.03, nose=1.05, bridge=-1.0, tip=-1, mouth=1.0, lips=1.14, lipout=.3, eye=1.00, apart=.6, tilt=1, smile=0.4),
 # brown, small face, pointed chin, large eyes, neutral
 'f12': dict(jaw=-3.0, bone=0, cheek=1.8, hollow=1.5, long=1.0, chin=0.87, chinup=0, nose=.96, bridge=-.4, tip=-.6, noseup=1, mouth=0.95, lips=1.14, eye=1.04, tilt=3, open=0, smile=.08),

 'm1': dict(jaw=0, bone=1, cheek=1.2, hollow=1.5, long=.98, chin=1.0, nose=1.0, bridge=-.8, tip=-1, mouth=.97, lips=1.05, ridge=-.8, eye=1.02, smile=.20),
 'm2': dict(jaw=2.0, bone=1.5, cheek=1.0, hollow=1, long=.98, chin=1.05, nose=1.02, bridge=-.5, mouth=1.0, lips=1.03, ridge=-.6, eye=1.0, smile=0.55),
 'm3': dict(jaw=-1.0, bone=0, cheek=1.6, hollow=2.2, long=.97, chin=.93, nose=.96, bridge=-.5, mouth=.96, lips=1.08, apart=.4, tilt=3, eye=1.02, open=.06, smile=.05),
 'm4': dict(jaw=-2.0, bone=-1.0, cheek=.8, hollow=1.5, long=1.01, chin=.92, nose=.95, bridge=-.4, mouth=.97, lips=1.06, eye=1.0, ridge=-.5, smile=.12),
 # was European: lower bridge, softer ridge, broader and shorter nose
 'm5': dict(jaw=1.0, bone=2.0, cheek=1.8, hollow=2.0, long=0.97, chin=1.0, nose=1.09, bridge=-3.6, tip=-3.0, noseup=1.2, mouth=.98, lips=1.14, ridge=-2.0, brow=.8, apart=.6, eye=.98, tilt=2, smile=0.5),
 'm6': dict(jaw=2.2, bone=2.0, cheek=2.6, hollow=2.5, long=0.96, chin=1.08, nose=1.0, bridge=-.8, mouth=1.0, lips=1.06, ridge=-.6, eye=.98, smile=0.6),
 # looked 35 to 40: slimmer jaw, larger and opener eyes, shorter chin, small nose
 'm7': dict(jaw=-4.0, bone=-1.2, cheek=2.0, hollow=2.6, long=0.95, chin=.86, chinup=1.5, nose=.90, bridge=-.6, tip=-.8, noseup=1.5, mouth=.95, lips=1.16, ridge=-1.0, brow=.8, eye=1.08, tilt=3, open=.13, smile=0.3),
 # was African: narrower wings, higher root, calmer lips, mouth less forward
 'm8': dict(jaw=-.5, bone=1.5, cheek=1.6, hollow=1.5, long=.97, chin=.98, chinout=1.2, nose=.90, bridge=.4, tip=-.3, mouth=.95, lips=.90, lipout=-2.2, ridge=-1.2, eye=1.0, tilt=3, open=.03, smile=.40),
 'm9': dict(jaw=0, bone=1.5, cheek=1.8, hollow=2.0, long=.96, chin=.95, nose=1.06, bridge=-2.8, tip=-2.8, noseup=1, mouth=.96, lips=1.06, lipout=-.8, ridge=-1.8, brow=.6, apart=.4, tilt=2, eye=1.0, smile=.02),
 'm10': dict(jaw=-2.0, bone=.5, cheek=1.2, hollow=2.0, long=1.01, chin=.90, nose=.94, bridge=-.3, mouth=.97, lips=1.08, apart=.3, tilt=4, eye=1.0, open=.06, ridge=-.5, smile=-.02),
 'm11': dict(jaw=-1.5, bone=1.0, cheek=1.6, hollow=1.8, long=.96, chin=.93, chinout=1, nose=.89, bridge=.2, tip=-1.5, mouth=.92, lips=.95, lipout=-2.0, ridge=-1.4, brow=.5, eye=1.03, tilt=2, open=.03, smile=.55),
 'm12': dict(jaw=1.0, bone=.8, cheek=1.5, hollow=1.5, long=.97, chin=1.04, nose=.97, bridge=-.5, mouth=.94, lips=1.06, ridge=-.6, eye=1.02, open=.03, smile=.15),
}
LOOKS = {k: {**BASE, **v} for k, v in LOOKS.items()}
for k, v in dict(f5=.20, f10=.16, f9=.20, m2=.18, m6=.20, m11=.16).items(): LOOKS[k].update(teeth=v, smile=max(LOOKS[k]['smile'], .85))          # they laugh with open lips
# They looked like fourteen: longer below the eyes, less baby fat, smaller eyes.
for k, v in dict(f1=dict(long=1.03, cheek=1.2), f2=dict(long=1.06, cheek=.6, hollow=.9, chin=.95), f4=dict(long=1.07, temple=-2.2, eye=.95, chin=.90), f5=dict(long=1.055, cheek=1.0, hollow=1.0, chinup=0, noseup=.5, eye=.97, chin=1.0), f7=dict(long=1.01),
                 f9=dict(long=1.06, cheek=.7, hollow=1.0, chinup=0, noseup=.2, eye=.98), f10=dict(long=1.045, cheek=1.2, hollow=1.8, eye=1.01), f11=dict(long=1.05, cheek=.7, hollow=1.0, eye=.98), f12=dict(long=1.045, cheek=1.0, eye=1.0), f8=dict(long=1.02)).items(): LOOKS[k].update(v)
# Tone of the skin against the one it had, for head, arms and hands (linear light).
TONE = {'m5': (.84, .80, .76), 'm9': (.83, .80, .76), 'm8': (1.20, 1.24, 1.24), 'm11': (1.17, 1.21, 1.20), 'm7': (.95, .94, .92)}
# The hair of the girls as a shape, see hair6.py. Millimetres. volume: how far it stands off the crown. long: how far below the joint of the neck it ends. locks: side and length of hair in front of a shoulder.
# high: where a puff, a tail or a bun sits (from the middle of the eyes), its size, how far it leans back. ears: so far into the head, below a bob.
HAIR6 = {
 'f1': dict(ears=8), 'f3': dict(ears=10, volume=7, long=185, round=136, wavy=.0025), 'f7': dict(ears=10), 'f10': dict(ears=9), 'f5': dict(ears=10, volume=6, long=-20, round=138),
 'f2': dict(volume=8, high=((0, .086, -.022), .86, 62)),
 'f4': dict(volume=10, long=150, locks=((1, 150),)),
 'f6': dict(volume=11, high=((0, .084, -.046), 1.15, 14), aside=.075),
 'f8': dict(volume=11, long=190, locks=((-1, 150),)),
 'f9': dict(volume=6, long=90, wavy=.006, locks=((1, 110),)),
 'f11': dict(volume=10, long=170, wavy=.004),
 'f12': dict(volume=10, high=((0, .087, -.014), 1.0, 68)),
}
