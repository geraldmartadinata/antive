"""Frozen synthetic development benchmark, written before parser changes (not a holdout)."""
import csv
from pathlib import Path

KEYS = ('item','price','method','months','interest','dp','fees','payment','recurring')
TARGET = Path(__file__).with_name('dev_slots.csv')

def generate():
    rows = []
    def add(slice_, text, item=None, price=None, method=None, months=None,
            interest=None, dp=None, fees=None, payment=None, recurring=None):
        rows.append(dict(zip(('id','slice','text',*KEYS),
                    (f'S{len(rows)+1:03}',slice_,text,item,price,method,months,interest,dp,fees,payment,recurring),strict=True)))

    # Product names and values are fictional. Different surface forms are deliberate.
    cash_cases = [
        ('Mau beli {item} {p} tunai','sepatu lari',275),
        ('Pengen {item} seharga {p}, bayar cash','jaket denim',425),
        ('Aku mau beli {item}, {p}, bayar penuh','meja lipat',360),
        ('Besok ingin beli {item} harga {p} tunai','kipas kecil',215),
        ('Gw ngincer {item} {p} kontan','tas punggung',460),
        ('Mau ambil {item} harga {p} sekali bayar','speaker mini',790),
        ('Aku berencana membeli {item} {p} cash','kursi kerja',830),
        ('Mau upgrade {item} {p} tunai','headset',525),
        ('Mau beli {item} {p}, ongkir gratis, tunai','sandal',175),
        ('Mau beli {item} harga {p} tunai, bukan karena promo','lampu meja',128),
        ('Pengen beli {item} {p} langsung lunas','panci',305),
        ('Mau pesan {item} {p}, bayar langsung','baju olahraga',230),
        ('Mau tebus {item} {p} tunai','rak buku',455),
        ('Naksir {item} {p} tunai','jam tangan',350),
        ('Mau beli {item} {p} cash, saldo 4 juta','kaos kaki',75),
        ('Rencana beli {item} {p} kontan','payung lipat',87),
        ('Mau beli {item} seharga {p} tunai, promo','dompet kain',118),
        ('Mau beli {item} {p} tunai dong','kacamata',245),
        ('Tolong hitung dong, mau beli {item} {p} cash','charger',128),
        ('Mau ganti {item}, harga {p} tunai','mouse',390),
        ('Mau beli {item} {p}, admin 5rb, cash','poster',52),
        ('Mau beli {item} {p}, tanpa biaya admin, tunai','seprai',225),
        ('Nanti mau beli {item} {p} cash','senter',96),
        ('Mau beli {item} {p} cash, ongkir 10rb','helm sepeda',480),
        ('Mau beli {item} {p} tunai, biaya layanan 20rb','tiket pameran',150),
        ('Aku ingin membeli {item}, {p} kontan','kotak penyimpanan',135),
        ('Mau beli {item} {p}, admin 12rb tunai','botol minum',107),
        ('Mau beli {item} {p} tunai, tanpa biaya tambahan','piring',88),
        ('Mau checkout {item} {p} cash','keyboard',385),
        ('Mau beli {item} {p}, bayar sekali','alat tulis',90),
        ('Mau beli {item} {p} cash, ga pakai paylater','handuk',69),
        ('Mau beli {item} {p} tunai, biaya pemasangan 40rb','rak dinding',370),
        ('Mau beli {item} {p}, ongkos kirim 15rb, cash','teko listrik',285),
        ('Mau beli {item} {p}, biaya awal 25rb, tunai','kunci sepeda',111),
        ('Mau beli {item} {p}, cash, nggak karena fomo','celana panjang',210),
        ('Mau beli {item} {p} tunai, diskon 5rb','notebook',45),
        ('Mau beli {item} {p} cash dong ya','topi',145),
        ('Mau beli {item} {p} tunai, penghasilan 3 juta','baju hujan',160),
        ('Mau beli {item} harga {p} dengan cash','alat cukur',195),
        ('Mau beli {item} {p}, biaya administrasi 8rb, bayar kontan','kursus online',210),
    ]
    fee_map = {8:0,20:5000,21:0,23:10000,24:20000,26:12000,27:0,31:40000,32:15000,33:25000,39:8000}
    for i,(template,item,p) in enumerate(cash_cases):
        amount = (f'Rp{p*1000:,}'.replace(',','.') if i%4==0 else
                  f'{p} ribu' if i%4==1 else f'{p}rb' if i%4==2 else f'{p}k')
        add('cash_or_colloquial',template.format(item=item,p=amount),item,p*1000,'cash',fees=fee_map.get(i))

    # Each family changes financing wording and multiple independent observed slots.
    # No inferred cost or implicit zero; only expressed values and duration.
    financing_cases = [
      ('Mau beli {item} {p}, cicilan {m} bulan, dp {d}, bunga {r}% flat per tahun, biaya admin {f}',6),
      ('Ingin beli {item} harga {p}, tenor {m}x, uang muka {d}, bunga {r} persen, biaya layanan {f}',12),
      ('Mau cicil {item} {p}, tenor {m} bln, uang muka {d}, bunga {r}%, ongkir {f}',18),
      ('Mau beli {item} seharga {p}, angsur {m} bulan, panjar {d}, bunga {r}% flat per bulan, administrasi {f}',24),
      ('Aku mau beli {item} {p} paylater, tenor setahun, DP {d}, bunga {r}%, biaya awal {f}',12),
      ('Mau beli {item} {p}, cicilan 1 tahun, DP {d}, bunga {r}% per tahun, fee {f}',12),
      ('Mau beli {item}, harga tunai {p}, kredit {m} bulan, dp {d}, bunga {r} persen, biaya transaksi {f}',9),
      ('Rencana beli {item} {p}, cicil setahun, uang muka {d}, bunga {r}% flat, biaya proses {f}',12),
      ('Mau beli {item} {p} pakai kredit, tenor {m}x, dp {d}, bunga {r}% anuitas per bulan, biaya tambahan {f}',4),
      ('Mau beli {item} harga {p}, angsuran mengikat {m} bulan, DP {d}, bunga {r}% per tahun, biaya admin {f}',8),
      ('Mau beli {item} {p}, tenor satu tahun, dp {d}, bunga {r}% flat per tahun, ongkos kirim {f}',12),
      ('Mau beli {item} {p}, nyicilan {m} bulan, dp {d}, bunga {r}%, biaya platform {f}',10),
    ]
    names = ['laptop belajar','lemari','sepeda lipat','kamera saku','monitor','tablet','komputer mini','sofa','kasur','televisi','alat musik','lemari pendingin','mesin jahit','kompor','mesin cuci','proyektor','printer','kursi ergonomis','telepon genggam','skuter','kulkas mini','meja makan','pompa air','pemanas air','vacuum cleaner','bor listrik','drone hobi','kacamata resep','oven listrik','kabin penyimpanan','alat olahraga','ponsel','sepeda listrik','kamera instan','kunci pintar','piano digital','kipas menara','rak besi','mesin kopi','penjernih udara','headphone studio','speaker aktif','kotak pendingin','lensa kamera','peralatan dapur','kursi santai','laptop kerja','pengering pakaian','lemari kaca','kasur lipat','monitor gambar','alat reparasi','tablet gambar','jam pintar','sepeda gunung','mesin pencetak','tenda','kamera video','pendingin ruangan','kursi lipat']
    for i,item in enumerate(names):
        template,m = financing_cases[i%len(financing_cases)]
        p,d,f,r = 2400+75*i,150+25*(i%10),20+3*(i%6),2+(i%8)
        add('financing',template.format(item=item,p=f'{p}rb',m=m,d=f'{d}rb',f=f'{f}rb',r=r),
            item,p*1000,'installment',m,r,d*1000,f*1000)

    # Contrastive and missing/ambiguous cases: requested fields can be unknown.
    for row in [
        ('mau beli HP 3jt, bayar 500rb x6','HP',3000000,'installment',6,None,None,None,500000),
        ('mau beli HP 3jt, bayar 500rb 6x','HP',3000000,'installment',6,None,None,None,500000),
        ('mau beli HP 3jt, tenor 6 x','HP',3000000,'installment',6),
        ('mau beli HP 3jt, cicil 6x aja','HP',3000000,'installment',6),
        ('mau beli HP 3jt, tenor setahun atau 6x','HP',3000000,'installment',None),
        ('mau beli HP 3jt, tenor setahun, garansi 2 tahun','HP',3000000,'installment',12),
        ('pake paylater 6x buat laptop 7,5 juta gimana','laptop',7500000,'installment',6),
        ('mau beli laptop 5jt, tenor setahun, dp 1jt','laptop',5000000,'installment',12,None,1000000),
        ('mau beli tablet 1jt 6x tanpa dp','tablet',1000000,'installment',6,None,0),
        ('mau beli jaket 250rb dong','jaket',250000,None),
        ('mau beli tas 2 juta dong','tas',2000000,None),
        ('cek dong mau beli meja 300rb tunai','meja',300000,'cash'),
        ('Bgt tws baru 250rb tunai','tws baru',250000,'cash'),
        ('Racun tiktok nih, serum 129k','serum',129000,None),
        ('Duh pengen beli serum 129k cash','serum',129000,'cash'),
        ('Wah mau beli jaket 425rb kontan','jaket',425000,'cash'),
        ('mau beli helm 1jt, DP 10 persen','helm',1000000,'installment',None,None,None),
        ('mau beli kulkas harga 2,4 hingga 2,8 jt','kulkas',None,None),
        ('mau beli HP harga Rp1.500.000–Rp1.700.000','HP',None,None),
        ('mau beli laptop harga 3 juta atau 4 juta','laptop',None,None),
        ('mau beli tas 4 juta, tenor 3-6 bulan','tas',4000000,'installment',None),
        ('mau beli lemari 2jt, dp 3jt, cicilan 12 bulan','lemari',2000000,'installment',12,None,None),
        ('mau beli sepeda 2jt, bunga 0 persen, cicilan 12 bulan','sepeda',2000000,'installment',12,0),
        ('mau beli kamera 4jt, tanpa dp, admin nol, tenor 2 tahun','kamera',4000000,'installment',24,None,0,0),
        ('mau beli baju 400rb, cicilan atau tunai','baju',400000,None),
        ('mau beli kulkas 3jt nggak pakai paylater','kulkas',3000000,None),
        ('mau beli motor 5jt, cicilan 450rb per bulan','motor',5000000,'installment',None,None,None,None,450000),
        ('mau beli HP 2jt, biaya tambahan 20rb atau 30rb tunai','HP',2000000,'cash',None,None,None,None),
        ('mau beli headset 600rb, tanpa ongkos kirim, cash','headset',600000,'cash',None,None,None,0),
        ('mau beli router 600rb, biaya rutin 20rb per bulan tunai','router',600000,'cash',None,None,None,None,None,20000),
        ('mau beli lemari 1jt cash, biaya total awal 200rb','lemari',1000000,'cash',None,None,None,None),
        ('mau beli kaus 100rb cash, jumlahnya 2 pcs','kaus',100000,'cash'),
        ('mau beli tas 600rb, tenor 0 bulan','tas',600000,'installment',None),
        ('mau beli HP 3jt, cicilan 72 bulan','HP',3000000,'installment',None),
        ('mau beli ponsel 4jt, dp Rp0, bunga nol, tenor 6 bulan','ponsel',4000000,'installment',6,0,0),
        ('mau beli motor 7jt, cicilan pertama 500rb, tenor 12 bulan','motor',7000000,'installment',12,None,None,None,500000),
        ('mau beli charger 100rb, harga tiap buah','charger',None,None),
        ('mau beli laptop 6jt, pembayaran gagal','',None,None),
        ('aku hanya tanya harga headset 500rb','',None,None),
        ('teman mau beli headphone 250rb','',None,None),
        ('transfer gagal Rp250rb','',None,None),
        ('saldo 250 ribu, uang masuk','',None,None),
        ('cari jadwal kuliah','',None,None),
        ('mau beli tas 400rb tunai, tabungan 5jt','tas',400000,'cash'),
        ('mau beli sepatu 1jt cash, cicilan lama 300rb','sepatu',1000000,'cash'),
        ('mau beli kopi Rp35rb, harga per gelas','kopi',None,None),
        ('mau beli tas Rp300.000, tunai, biaya layanan 25rb','tas',300000,'cash',None,None,None,25000),
        ('mau beli notebook 30rb tunai, dp enggak ada','notebook',30000,'cash',None,None,0),
        ('mau beli tablet, cash, harga belum tahu','tablet',None,'cash'),
        ('mau beli tablet Rp2.000.000 dengan tenor 6x','tablet',2000000,'installment',6),
    ]:
        add('edges',*row)

    # Explicit currencies use frozen old ECB fixture at 2026-12-20 (known reference).
    # Ambiguous dollar and unsupported VND are never silently treated as IDR.
    from decimal import Decimal, ROUND_HALF_UP
    def usd(a): return int((Decimal(a)*Decimal('19717.36')/Decimal('1.0704')).quantize(Decimal(1),rounding=ROUND_HALF_UP))
    for s,i,p,m in [
        ('mau beli jaket 50 dolar','jaket',None,None),
        ('mau beli sandal $20','sandal',None,None),
        ('mau beli jaket USD 50','jaket',usd(50),None),
        ('mau beli sepatu USD 25 tunai','sepatu',usd(25),'cash'),
        ('mau beli tas 50 dong Vietnam','tas',None,None),
        ('mau beli tas VND 50','tas',None,None),
        ('mau beli jaket dolar AS 50','jaket',usd(50),None),
        ('mau beli buku USD 30 cash','buku',usd(30),'cash'),
        ('mau beli tas USD 50 atau USD 60','tas',None,None),
        ('mau beli kemeja 50 dong','kemeja',None,None),
        ('mau beli sepatu EUR 50','sepatu',int(Decimal('19717.36')*50),None),
        ('mau beli tas USD 20 dan biaya Rp10rb','tas',None,None),
    ]: add('fx',s,i,p,m)
    assert len(rows) >= 150 and len({r['text'] for r in rows})==len(rows)
    return rows

if __name__ == '__main__':
    with TARGET.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=('id','slice','text',*KEYS),lineterminator='\n')
        w.writeheader(); w.writerows(generate())
