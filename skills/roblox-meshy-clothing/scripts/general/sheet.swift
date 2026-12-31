import AppKit
let a=CommandLine.arguments;let f=Array(a[2...]);let s=500;let rows=(f.count+3)/4
let r=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:4*s,pixelsHigh:rows*s,bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!
NSGraphicsContext.current=NSGraphicsContext(bitmapImageRep:r)
for (i,p) in f.enumerated(){NSImage(contentsOfFile:p)!.draw(in:NSRect(x:(i%4)*s,y:(rows-1-i/4)*s,width:s,height:s))}
NSGraphicsContext.current!.flushGraphics()
try! r.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:a[1]))
