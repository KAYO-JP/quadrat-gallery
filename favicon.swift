// Build square favicons from a KAO face on the brand paper colour.
// usage: swift favicon.swift <src.png> <outDir>
import Foundation
import ImageIO
import CoreGraphics

let src = CommandLine.arguments[1]
let outDir = CommandLine.arguments[2]
let bg = (r: 233.0/255, g: 231.0/255, b: 224.0/255)   // --paper #e9e7e0
let pad = 0.14                                          // margin fraction

guard let s = CGImageSourceCreateWithURL(URL(fileURLWithPath: src) as CFURL, nil),
      let img = CGImageSourceCreateImageAtIndex(s, 0, nil) else { fatalError("read \(src)") }

func render(_ size: Int) -> CGImage {
    let cs = CGColorSpace(name: CGColorSpace.sRGB)!
    let ctx = CGContext(data: nil, width: size, height: size, bitsPerComponent: 8,
                        bytesPerRow: 0, space: cs,
                        bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
    ctx.setFillColor(red: bg.r, green: bg.g, blue: bg.b, alpha: 1)
    ctx.fill(CGRect(x: 0, y: 0, width: size, height: size))
    let box = Double(size) * (1 - 2 * pad)
    let iw = Double(img.width), ih = Double(img.height)
    let sc = min(box / iw, box / ih)
    let w = iw * sc, h = ih * sc
    ctx.interpolationQuality = .high
    ctx.draw(img, in: CGRect(x: (Double(size) - w) / 2, y: (Double(size) - h) / 2, width: w, height: h))
    return ctx.makeImage()!
}

func write(_ image: CGImage, _ path: String) {
    let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: path) as CFURL, "public.png" as CFString, 1, nil)!
    CGImageDestinationAddImage(d, image, nil)
    CGImageDestinationFinalize(d)
    print("  wrote \(path)")
}

write(render(512), outDir + "/favicon-512.png")
write(render(180), outDir + "/apple-touch-icon.png")
write(render(48),  outDir + "/favicon-48.png")
