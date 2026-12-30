"""Create fictional receipt PNGs and two clearly synthetic demo JPEGs. No inputs from real receipts."""
from argparse import ArgumentParser
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont

ANGLES=(0,-2,2,-5,5,-10,10)
FONT_DIR=Path('/usr/share/fonts/truetype/dejavu')
ITEMS=('Buku Catatan','Tas Kain','Kabel USB','Sepatu Lari','Termos Mini','Lampu Meja','Parfum Melati','Mouse Nirkabel','Kotak Pensil','Jaket Hujan')
LAYOUTS=('Toko Fiktif','Rincian Pesanan','Dokumen Contoh','Checkout')

@dataclass(frozen=True)
class Case:
    id: str
    item: str
    layout: str
    price: int
    shipping: int
    discount: int

    @property
    def total(self): return self.price+self.shipping-self.discount

def cases():
    for layout_ix, layout in enumerate(LAYOUTS):
        for ix,item in enumerate(ITEMS):
            yield Case(f'L{layout_ix+1:02}R{ix+1:02}',item,layout,45_000+13_000*ix+21_500*layout_ix,4500+1500*(ix%5),2500+1000*(ix%6))

def money(n): return f'Rp{n:,}'.replace(',','.')

def font(size, bold=False, font_dir=FONT_DIR):
    return ImageFont.truetype(str(font_dir/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')),size)

def render(c,angle=0,font_dir=FONT_DIR, *, demo=False):
    # Realistic separated OCR boxes and price distractors by design, not a memorized sample layout.
    img=Image.new('RGB',(800,560),'white'); d=ImageDraw.Draw(img)
    header=('ANTIVE · CONTOH FIKTIF','BUKAN BUKTI PEMBAYARAN')
    d.rectangle((20,20,780,540),outline='#b7b7bc',width=2)
    d.text((45,40),header[0],font=font(27,True,font_dir),fill='#202020')
    d.text((45,79),c.layout,font=font(27,True,font_dir),fill='#202020')
    d.text((45,116),header[1],font=font(19,False,font_dir),fill='#333333')
    d.line((40,151,760,151),fill='#909090',width=2)
    total_label=('Total Pembayaran','Total Dibayar','Grand Total','Total Tagihan')[LAYOUTS.index(c.layout)]
    labels=[('Nama Barang:' if demo else 'Nama Barang',c.item),('Subtotal',money(c.price)),('Biaya Pengiriman',money(c.shipping)),('Diskon',f'-{money(c.discount)}'),(total_label,money(c.total))]
    for i,(label,value) in enumerate(labels):
        y=178+i*61 if c.layout in (LAYOUTS[0],LAYOUTS[1]) else 180+i*59
        is_total=i==len(labels)-1
        f=font(29 if is_total else 25,is_total,font_dir)
        if is_total: d.line((45,y-17,755,y-17),fill='#606060',width=2)
        d.text((46,y),label,font=f,fill='#111111')
        d.text((754,y),value,font=f,fill='#111111',anchor='ra')
    d.text((45,505),f'Kode contoh {c.id}',font=font(18,False,font_dir),fill='#383838')
    if angle: img=img.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True,fillcolor='white')
    return img

def bytes_for(c,angle=0,font_dir=FONT_DIR,fmt='PNG', *, demo=False):
    b=BytesIO(); render(c,angle,font_dir,demo=demo).save(b,format=fmt,quality=93); return b.getvalue()

def main():
    p=ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--font-dir',type=Path,default=FONT_DIR);p.add_argument('--demo-dir',type=Path);args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    rows=[]
    all_cases=list(cases())
    for c in all_cases:
        for angle in ANGLES:
            data=bytes_for(c,angle,args.font_dir);name=f'{c.id}_{angle:+03d}.png';(args.output/name).write_bytes(data)
            rows.append(dict(id=c.id,angle=angle,layout=c.layout,item=c.item,total=c.total,file=name,sha256=sha256(data).hexdigest()))
    (args.output/'manifest.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    if args.demo_dir:
        args.demo_dir.mkdir(parents=True,exist_ok=True)
        for i,c in enumerate((all_cases[6],all_cases[37]),1):
            (args.demo_dir/f'sampel-{i}.jpg').write_bytes(bytes_for(c,0,args.font_dir,'JPEG',demo=True))
    print(f'{len(rows)} fictional images, {len(all_cases)} originals; angles {ANGLES}')

if __name__=='__main__': main()
