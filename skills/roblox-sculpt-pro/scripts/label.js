// osascript -l JavaScript label.js OUT.jpg TITLE PICTURE COLS "name|name|name" "row|row|row" : a heading, the names over the columns, the views beside the rows
ObjC.import("AppKit");
function run(v) {
  const [out, title, pic, , names, rows] = v, N = names.split("|"), R = (rows || "").split("|");
  const rep = $.NSBitmapImageRep.imageRepWithData($.NSData.dataWithContentsOfFile(pic));
  const W = Number(rep.pixelsWide), H = Number(rep.pixelsHigh), top = 150, side = 0;
  const b = $.NSBitmapImageRep.alloc.initWithBitmapDataPlanesPixelsWidePixelsHighBitsPerSampleSamplesPerPixelHasAlphaIsPlanarColorSpaceNameBytesPerRowBitsPerPixel(null, W, H + top, 8, 4, true, false, $.NSDeviceRGBColorSpace, W * 4, 32);
  const g = $.NSGraphicsContext.graphicsContextWithBitmapImageRep(b); $.NSGraphicsContext.setCurrentContext(g);
  $.NSColor.colorWithDeviceRedGreenBlueAlpha(.10, .12, .17, 1).set; $.NSRectFill($.NSMakeRect(0, 0, W, H + top));
  rep.drawInRect($.NSMakeRect(0, 0, W, H));
  const text = (s, x, y, size, c, mid) => {
    const a = $.NSMutableDictionary.alloc.init; a.setObjectForKey($.NSFont.boldSystemFontOfSize(size), $.NSFontAttributeName); a.setObjectForKey($.NSColor.colorWithDeviceRedGreenBlueAlpha(c[0], c[1], c[2], 1), $.NSForegroundColorAttributeName);
    const t = $.NSString.alloc.initWithUTF8String(s), w = t.sizeWithAttributes(a).width; t.drawAtPointWithAttributes($.NSMakePoint(mid ? x - w / 2 : x, y), a);
  };
  text(title, 24, H + 88, 38, [1, 1, 1], false);
  const col = [[1, .62, .55], [.55, 1, .68], [.62, .80, 1]];
  N.forEach((n, i) => text(n, W / N.length * (i + .5), H + 20, 40, col[i % 3], true));
  R.forEach((r, i) => { if (!r) return; const y = H - H / R.length * i - 50; $.NSColor.colorWithDeviceRedGreenBlueAlpha(.10, .12, .17, .82).set; $.NSRectFillUsingOperation($.NSMakeRect(0, y - 6, 36 + r.replace(/[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]/g, "").length * 17, 50), 2); text(r, 16, y, 28, [1, 1, 1], false); });
  b.representationUsingTypeProperties($.NSBitmapImageFileTypeJPEG, $({NSImageCompressionFactor: .88})).writeToFileAtomically(out, true);
  return out + " " + W + "x" + (H + top);
}
