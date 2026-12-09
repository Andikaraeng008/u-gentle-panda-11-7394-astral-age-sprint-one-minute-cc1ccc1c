#!/usr/bin/env python3
"""STARWARD PILOT - original programmatic 80s New Age space-magic pilot.
Renders frames with Pillow, synth audio with stdlib, muxes with ffmpeg."""
import math, os, random, struct, subprocess, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DUR = 720, 1280, 15, 48
ROOT = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(ROOT, "frames")
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
random.seed(1984)
STARS = [(random.random()*W, random.random()*H, random.random()*2.2+0.6,
          random.choice([(255,255,255),(170,240,255),(255,210,240),(255,240,190)])) for _ in range(420)]

def font(p, s): return ImageFont.truetype(p, s)
def lerp(a, b, t): return a + (b-a)*t
def mix(c1, c2, t): return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))

def background(t, hue=0):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img, "RGBA")
    top = mix((8, 4, 40), (30, 4, 60), hue); bot = mix((40, 6, 80), (90, 10, 90), hue)
    for y in range(0, H, 4):
        d.rectangle([0, y, W, y+4], fill=mix(top, bot, y/H))
    # nebula blobs
    for i, (cx, cy, r, col) in enumerate([(140,300,300,(255,40,160)),(580,520,340,(0,200,255)),
                                          (300,900,380,(130,60,255)),(620,1080,260,(255,140,40))]):
        glow = Image.new("RGBA", (W, H), (0,0,0,0)); gd = ImageDraw.Draw(glow)
        px = cx + math.sin(t*0.15+i)*30
        gd.ellipse([px-r, cy-r, px+r, cy+r], fill=col+(52,))
        img = Image.alpha_composite(img.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(90)))
    d = ImageDraw.Draw(img, "RGBA")
    for x, y, r, c in STARS:
        yy = (y + t*36*(0.4+r*0.3)) % H
        tw = 0.55 + 0.45*math.sin(t*3+x)
        d.ellipse([x-r, yy-r, x+r, yy+r], fill=c+(int(230*tw),))
        if r > 2.1:
            d.line([x-r*5, yy, x+r*5, yy], fill=c+(90,), width=1)
            d.line([x, yy-r*5, x, yy+r*5], fill=c+(90,), width=1)
    # synthwave horizon grid low
    for i in range(9):
        y = H-190+i*i*2.6
        d.line([0, y, W, y], fill=(255, 60, 200, 70), width=2)
    return img

def glow_circle(img, cx, cy, r, col, alpha=120, blur=40):
    g = Image.new("RGBA", (W, H), (0,0,0,0)); gd = ImageDraw.Draw(g)
    gd.ellipse([cx-r, cy-r, cx+r, cy+r], fill=col+(alpha,))
    return Image.alpha_composite(img, g.filter(ImageFilter.GaussianBlur(blur)))

def planet(d, cx, cy, r, c1, c2):
    for i in range(int(r), 0, -3):
        d.ellipse([cx-i, cy-i, cx+i, cy+i], fill=mix(c2, c1, i/r)+(255,))
    d.arc([cx-r*1.7, cy-r*0.42, cx+r*1.7, cy+r*0.42], 8, 172, fill=(255,220,150,220), width=7)
    d.arc([cx-r*1.85, cy-r*0.48, cx+r*1.85, cy+r*0.48], 8, 172, fill=(0,240,255,160), width=3)

def mothership(d, cx, cy, s, t):
    # crystal mothership: faceted hull, spires, lit windows
    hull = [(cx-190*s, cy), (cx-110*s, cy-70*s), (cx+120*s, cy-70*s), (cx+205*s, cy),
            (cx+110*s, cy+62*s), (cx-110*s, cy+62*s)]
    d.polygon(hull, fill=(38, 60, 130, 255), outline=(140, 240, 255, 255), width=max(2,int(4*s)))
    d.polygon([(cx-110*s,cy-70*s),(cx,cy-118*s),(cx+120*s,cy-70*s)], fill=(90,180,255,230),
              outline=(220,250,255,255), width=max(2,int(3*s)))
    for dx, hh in [(-150,120),(-70,175),(0,215),(75,165),(150,110)]:
        d.polygon([(cx+(dx-22)*s, cy-55*s),(cx+dx*s, cy-(55+hh)*s),(cx+(dx+22)*s, cy-55*s)],
                  fill=(150,90,255,215), outline=(255,190,255,255), width=max(1,int(2*s)))
        pulse = 0.6+0.4*math.sin(t*4+dx)
        d.ellipse([cx+dx*s-7*s, cy-(62+hh)*s, cx+dx*s+7*s, cy-(48+hh)*s],
                  fill=(255,240,170,int(255*pulse)))
    for i in range(-6, 7):
        wx = cx+i*26*s; wy = cy+8*s+abs(i)*3*s
        d.ellipse([wx-6*s, wy-6*s, wx+6*s, wy+6*s], fill=(255,220,120,255))
    d.line([cx-190*s, cy, cx+205*s, cy], fill=(255,80,210,255), width=max(2,int(5*s)))

def girl(d, cx, cy, s, t, chant=False):
    """Comet-girl: flowing teal-magenta hair = comet tail, gold circlet, white dress."""
    bob = math.sin(t*2.2)*8*s; cy += bob
    # comet hair trail sweeping left-down
    for k in range(7):
        off = k*16*s; wave = math.sin(t*3+k*0.8)*22*s
        col = mix((0,240,255), (255,40,200), k/6)
        d.line([(cx-10*s, cy-95*s+k*7*s), (cx-150*s-off, cy-40*s+wave+k*16*s),
                (cx-300*s-off*1.6, cy+70*s+wave*1.4+k*22*s)], fill=col+(210-k*22,), width=max(3,int((17-k*2)*s)))
    # dress (flowing triangle gown)
    sway = math.sin(t*2.2)*14*s
    d.polygon([(cx-38*s, cy-30*s),(cx+42*s, cy-30*s),(cx+95*s+sway, cy+210*s),
               (cx+10*s+sway, cy+160*s),(cx-80*s+sway, cy+215*s)],
              fill=(245,240,255,255), outline=(255,190,80,255), width=max(2,int(4*s)))
    d.polygon([(cx-38*s,cy-30*s),(cx+42*s,cy-30*s),(cx+30*s,cy+45*s),(cx-28*s,cy+45*s)],
              fill=(120,40,200,255))
    # legs trailing
    d.line([(cx-5*s,cy+165*s),(cx-55*s,cy+255*s)], fill=(255,205,170,255), width=max(4,int(13*s)))
    d.line([(cx+25*s,cy+160*s),(cx-5*s,cy+265*s)], fill=(255,205,170,255), width=max(4,int(13*s)))
    # arms: raised chanting or reaching forward
    if chant:
        d.line([(cx+30*s,cy-15*s),(cx+105*s,cy-105*s)], fill=(255,205,170,255), width=max(4,int(12*s)))
        d.line([(cx-30*s,cy-15*s),(cx-95*s,cy-95*s)], fill=(255,205,170,255), width=max(4,int(12*s)))
    else:
        d.line([(cx+32*s,cy-15*s),(cx+130*s,cy-45*s)], fill=(255,205,170,255), width=max(4,int(12*s)))
        d.line([(cx-32*s,cy-15*s),(cx-95*s,cy+40*s)], fill=(255,205,170,255), width=max(4,int(12*s)))
    # head + hair cap + circlet + face
    d.ellipse([cx-46*s, cy-140*s, cx+46*s, cy-48*s], fill=(255,214,178,255))
    d.pieslice([cx-52*s, cy-152*s, cx+52*s, cy-58*s], 150, 395, fill=(20,200,230,255))
    d.arc([cx-50*s, cy-128*s, cx+50*s, cy-66*s], 175, 365, fill=(255,200,60,255), width=max(3,int(7*s)))
    d.ellipse([cx-8*s, cy-112*s, cx+8*s, cy-94*s], fill=(255,80,210,255))
    d.ellipse([cx+12*s, cy-96*s, cx+24*s, cy-82*s], fill=(30,20,60,255))  # eye
    d.arc([cx+8*s, cy-84*s, cx+34*s, cy-62*s], 15, 120, fill=(200,60,110,255), width=max(2,int(4*s)))
    d.ellipse([cx+22*s, cy-82*s, cx+42*s, cy-68*s], fill=(255,150,180,150))  # blush

def chrome_text(img, text, cy, size, sub=None):
    d = ImageDraw.Draw(img, "RGBA"); f = font(SERIF, size)
    box = d.textbbox((0,0), text, font=f); tw = box[2]-box[0]; x = (W-tw)//2
    for dy, col in [(6,(255,40,200,255)),(3,(0,220,255,255))]:
        d.text((x, cy+dy), text, font=f, fill=col)
    for i in range(size):
        c = mix((255,255,255),(120,180,255), i/size) if i < size//2 else mix((40,60,160),(230,240,255),(i-size//2)/(size/2))
        d.text((x, cy), text, font=f, fill=c+(255,)) if i == size-1 else None
    # gradient via mask
    mask = Image.new("L", (W,H), 0); md = ImageDraw.Draw(mask); md.text((x, cy), text, font=f, fill=255)
    grad = Image.new("RGBA", (W,H)); gd = ImageDraw.Draw(grad)
    for y in range(cy, cy+size+14):
        p = (y-cy)/(size+14)
        c = mix((255,255,255),(90,160,255),p*2) if p < .5 else mix((30,40,140),(240,250,255),(p-.5)*2)
        gd.line([0,y,W,y], fill=c+(255,))
    img.paste(grad, (0,0), mask)
    d = ImageDraw.Draw(img, "RGBA")
    d.line([x-30, cy+size+26, x+tw+30, cy+size+26], fill=(255,200,60,255), width=4)
    if sub:
        f2 = font(SANS, 30); b2 = d.textbbox((0,0), sub, font=f2)
        d.text(((W-(b2[2]-b2[0]))//2, cy+size+42), sub, font=f2, fill=(255,235,190,255))
    return img

def rings(d, cx, cy, t, n=4):
    for i in range(n):
        r = ((t*90 + i*70) % 300) + 30
        a = max(0, 230-int(r*0.7))
        d.ellipse([cx-r, cy-r*0.62, cx+r, cy+r*0.62], outline=(255,220,120,a), width=5)

def harp(d, x, y, t):
    for i in range(9):
        xx = x+i*34; top = y-150+abs(i-4)*16
        glow = 0.5+0.5*math.sin(t*6-i*0.9)
        d.line([xx, top, xx, y+150], fill=mix((0,200,255),(255,80,220),i/8)+(int(120+130*glow),), width=3)
        d.ellipse([xx-6, y+150-6, xx+6, y+150+6], fill=(255,230,150,255))
    d.arc([x-40, y-210, x+310, y+190], 200, 340, fill=(255,200,80,255), width=8)

def frame(t):
    scene = min(7, int(t//6)); lt = t - scene*6
    img = background(t, hue=scene/9)
    d = ImageDraw.Draw(img, "RGBA")
    if scene == 0:  # opening title + heroine
        img = glow_circle(img, 360, 560, 300, (255,60,200), 90); d = ImageDraw.Draw(img, "RGBA")
        planet(d, 610, 430, 64, (255,150,220), (90,40,180))
        girl(d, 350, 640, 1.25, t)
        img = chrome_text(img, "STARWARD", 150, 92, "A STAR-MAGIC PILOT")
    elif scene == 1:  # race
        mothership(d, 430, 380, 1.05, t)
        girl(d, 300+lt*22, 820, 1.0, t)
        for i in range(14):
            y = 200+i*72; x = (i*173 - t*520) % (W+240) - 120
            d.line([x, y, x+120, y], fill=(170,240,255,150), width=3)
        d.text((70, 1160), "THE RACE FOR THE LAST STAR", font=font(SANS, 30), fill=(255,235,190,255))
    elif scene == 2:  # laser harp chant
        harp(d, 210, 470, t)
        girl(d, 360, 900, 1.05, t, chant=True)
        rings(d, 360, 760, t)
        d.text((95, 130), "SHE SINGS THE SKY AWAKE", font=font(SANS, 32), fill=(190,245,255,255))
    elif scene == 3:  # crystal gates chase
        for i in range(3):
            gx = 150+i*220; gy = 330+i*260
            d.ellipse([gx-105, gy-150, gx+105, gy+150], outline=(0,240,255,230), width=9)
            d.ellipse([gx-82, gy-122, gx+82, gy+122], outline=(255,80,220,200), width=5)
        mothership(d, 470, 250, 0.72, t)
        girl(d, 300+math.sin(lt*1.6)*90, 760, 1.05, t)
    elif scene == 4:  # dying star
        img = glow_circle(img, 360, 430, 240, (120,120,180), 70); d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([240,310,480,550], fill=(70,70,110,255), outline=(180,190,230,255), width=5)
        for i in range(9):
            a = i*0.7+t*0.4
            d.line([360+math.cos(a)*70, 430+math.sin(a)*70, 360+math.cos(a)*118, 430+math.sin(a)*118],
                   fill=(20,20,50,255), width=6)
        girl(d, 360, 900, 1.1, t, chant=True); rings(d, 360, 720, t, 5)
        d.text((130, 120), "THE STAR IS DYING...", font=font(SANS, 36), fill=(220,225,255,255))
    elif scene == 5:  # reignition
        burst = min(1.0, lt/2.2)
        img = glow_circle(img, 360, 430, int(200+260*burst), (255,190,60), 150); d = ImageDraw.Draw(img, "RGBA")
        r = 95+55*burst
        d.ellipse([360-r,430-r,360+r,430+r], fill=(255,235,170,255))
        for i in range(16):
            a = i*math.pi/8 + t*0.25; L = (170+130*burst)*(1+0.18*math.sin(t*5+i))
            d.line([360+math.cos(a)*r, 430+math.sin(a)*r, 360+math.cos(a)*L, 430+math.sin(a)*L],
                   fill=(255,210,90,230), width=8)
        girl(d, 360, 920, 1.05, t, chant=True)
        d.text((140, 1180), "AND THE STAR ANSWERS", font=font(SANS, 32), fill=(255,240,200,255))
    elif scene == 6:  # victory surf
        planet(d, 150, 260, 92, (120,255,220), (30,90,200))
        mothership(d, 440, 330, 0.85, t)
        # comet surfboard trail
        for k in range(6):
            d.line([(430-k*8, 900+k*16),(120, 1080+k*20)], fill=mix((0,240,255),(255,40,200),k/5)+(190-k*24,), width=10-k)
        girl(d, 400, 760, 1.15, t)
        d.text((85, 120), "EVEN THE MOTHERSHIP BOWS", font=font(SANS, 30), fill=(255,235,190,255))
    else:  # finale title
        img = glow_circle(img, 360, 520, 320, (255,190,60), 110); d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([285,445,435,595], fill=(255,240,190,255))
        girl(d, 360, 860, 1.0, t)
        img = chrome_text(img, "STARWARD", 140, 92, "EPISODE ONE - SOON")
    # VHS grain + scanlines + vignette bars
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(int(t*15))
    for _ in range(260):
        x, y = rng.random()*W, rng.random()*H
        d.point((x, y), fill=(255,255,255,rng.randint(18,60)))
    for y in range(0, H, 6):
        d.line([0, y, W, y], fill=(0,0,0,26), width=1)
    if int(t*15) % 47 == 0:
        y = rng.randint(0, H-30); d.rectangle([0, y, W, y+16], fill=(255,255,255,36))
    return img.convert("RGB")

def audio(path):
    sr, n = 44100, DUR*44100
    chords = [[220,261.63,329.63],[174.61,220,261.63],[261.63,329.63,392],[196,246.94,293.66]]
    scale = [440,523.25,587.33,659.25,783.99,880,1046.5,1318.5]
    out = bytearray()
    for i in range(n):
        t = i/sr; ch = chords[int(t//6) % 4]
        v = sum(math.sin(2*math.pi*f*t)*0.10 for f in ch)
        v += math.sin(2*math.pi*ch[0]/2*t)*0.12
        step = int(t*2) % 8; lt = (t*2) % 1
        v += math.sin(2*math.pi*scale[step]*t)*0.16*math.exp(-lt*4)          # laser harp
        v += math.sin(2*math.pi*scale[(step+4) % 8]*t)*0.07*math.exp(-lt*5)
        chant = math.sin(2*math.pi*660*t + math.sin(2*math.pi*5*t)*2)*0.045  # chant shimmer
        v += chant*(0.5+0.5*math.sin(2*math.pi*t/6))
        fade = min(1.0, t/1.5, (DUR-t)/2.0)
        s = max(-1.0, min(1.0, v*fade*0.9))
        out += struct.pack("<hh", int(s*32767), int(s*32767))
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(bytes(out))

def main():
    os.makedirs(FRAMES, exist_ok=True)
    for i in range(FPS*DUR):
        frame(i/FPS).save(os.path.join(FRAMES, f"f{i:04d}.png"))
        if i % 120 == 0: print("frame", i, flush=True)
    wav = os.path.join(ROOT, "audio.wav"); audio(wav)
    subprocess.run(["ffmpeg","-v","error","-y","-framerate",str(FPS),"-i",os.path.join(FRAMES,"f%04d.png"),
                    "-i",wav,"-vf","scale=1080:1920:flags=lanczos","-r","24",
                    "-c:v","libx264","-pix_fmt","yuv420p","-crf","25","-preset","medium",
                    "-c:a","aac","-b:a","128k","-shortest",os.path.join(ROOT,"video.mp4")], check=True)
    print("video.mp4 done")

if __name__ == "__main__":
    main()
