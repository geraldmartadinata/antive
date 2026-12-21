const assert = require("node:assert/strict");
const test = require("node:test");
const {parseAmount, reviewImage, titleEvidence} = require("../design/antive-v2/receipt-ocr.js");

const lines = (...values) => values.map((text, index) => ({
  text,
  confidence: 96,
  bbox: {x0: 15, y0: 20 + 30 * index, x1: 580, y1: 40 + 30 * index},
}));

test("accepts both printed rupiah conventions and rejects mixed grouping", () => {
  assert.equal(parseAmount("Rp14.529.500,00"), 14529500);
  assert.equal(parseAmount("IDR 2,130,000.00"), 2130000);
  assert.equal(parseAmount("4,299.000"), null);
});

test("uses a verified checkout total rather than financing or subtotal", () => {
  const result = reviewImage(lines(
    "Rp550.000 x 3 bln",
    "Subtotal Pesanan Rp1.450.000",
    "Total Pembayaran Rp1.529.500",
  ));
  assert.equal(result.auto.amount, 1529500);
});

test("offers conflicting invoice amounts without filling a draft", () => {
  const result = reviewImage(lines("Subtotal Produk Rp2.400.000", "Total Pesanan Rp2.580.000",
    "Total Pembayaran Rp2.499.000"));
  assert.equal(result.auto, null);
  assert.deepEqual(result.options.map(x => x.amount).sort(), [2499000, 2580000]);
});

test("shows the order total alone when the reader also sees unpaired adjustments and prices", () => {
  const result = reviewImage(lines(
    "Rp750.000 Rp650.000",
    "Subtotal Produk Rp650.000",
    "Rp6.500",
    "-Rp195.000",
    "Biaya Layanan Rp2.000",
    "Total Pesanan Rp457.000",
  ));
  assert.equal(result.auto, null);
  assert.deepEqual(result.options.map(({kind, amount}) => [kind, amount]), [["total", 457000]]);
});

test("prefers the server's labeled total even if the same amount initially looked like an item price", () => {
  const result = reviewImage({
    lines: lines("Harga Rp457.000", "Subtotal Produk Rp650.000", "Rp6.500"),
    draft: {price:457000},
  });
  assert.equal(result.auto, null);
  assert.deepEqual(result.options.map(({kind, amount}) => [kind, amount]), [["total", 457000]]);
  assert.equal(result.options[0].bbox, undefined);
});

test("suggests an explicit rupiah total if OCR missed one grouping dot", () => {
  const result = reviewImage(lines("TOTAL TAGIHAN Rp1234.500"));
  assert.equal(result.auto, null);
  assert.equal(result.options[0].amount, 1234500);
});

test("asks for basket confirmation when an invoice lists several items", () => {
  const result = reviewImage(lines("NET TOTAL IDR 2,130,000.00", "NUMBER OF ITEMS : 2"));
  assert.equal(result.auto, null);
  assert.equal(result.multiple, true);
  assert.equal(result.options[0].amount, 2130000);
});

test("classifies displayed promotion prices without using discounts or monthly payments", () => {
  const result = reviewImage(lines(
    "THE QUENCHER PROTOUR FLIP STRAW TUMBLER",
    "Harga normal Rp750.000",
    "Harga promo Rp690.000",
    "Hemat Rp60.000",
    "Cicilan Rp230.000 per bulan",
  ));
  assert.equal(result.auto, null);
  assert.deepEqual(result.options.map(x => x.amount), [750000, 690000]);
});

test("retains the scale in compact promotion prices", () => {
  const result = reviewImage(lines("Harga promo Rp349rb", "Harga normal Rp1,2jt", "Rp93.000 x 12 bln"));
  assert.equal(result.auto, null);
  assert.deepEqual(result.options.map(x => x.amount), [349000, 1200000]);
});

test("preserves ringgit cents and asks for confirmation on a Malaysian invoice", () => {
  const result = reviewImage(lines("Unit Price (RM)", "Total 179.90", "Net Total 179.90"));
  assert.equal(result.foreign, true);
  assert.equal(result.auto, null);
  assert.deepEqual(result.options.map(({currency,amount})=>[currency,amount]),[["MYR",17990]]);
});

test("uses the ringgit marker when a second OCR pass reads the currency header", () => {
  const result = reviewImage(lines("Net Paid 1,449.00"),lines("Unit Price","(RM)"));
  assert.equal(result.auto,null);
  assert.deepEqual(result.options.map(({currency,amount})=>[currency,amount]),[["MYR",144900]]);
});

test("keeps currencies mixed on the same invoice out of implicit MYR conversion", () => {
  const result = reviewImage(lines("Unit Price (RM)", "Total USD 99.00", "Net Total 179.90"));
  assert.equal(result.auto,null);
  assert.deepEqual(result.options,[]);
});

test("does not interpret a number with unknown currency as rupiah", () => {
  const result = reviewImage(lines("Net Total 179.90"));
  assert.equal(result.currencyUnknown, true);
  assert.equal(result.auto, null);
  assert.deepEqual(result.options, []);
});

test("uses a readable edition prefix beside a detached OCR icon", () => {
  const words = ["@", "AFNAN", "Supremacy", "Collector's", "Edition", "..."].map((text, index) => ({
    text,
    confidence: 94,
    bbox: index===0 ? {x0: 100, y0: 112, x1: 140, y1: 150}
      : {x0: 240 + index * 56, y0: 90, x1: 286 + index * 56, y1: 111},
  }));
  const rows = lines("@ AFNAN Supremacy Collector's Edition ...", "Subtotal Produk Rp545.000",
    "Total Pesanan Rp475.000");
  rows[0] = {...rows[0], bbox:{x0:100,y0:90,x1:650,y1:150}, words};
  rows[1].bbox = {x0:15,y0:250,x1:580,y1:275};
  rows[2].bbox = {x0:15,y0:300,x1:580,y1:325};
  const data = {blocks:[{paragraphs:[{lines:rows}]}]};
  assert.equal(titleEvidence(data,{width:700,height:500})?.name,"AFNAN Supremacy Collector's Edition");
});
