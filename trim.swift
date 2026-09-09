// Auto-trim transparent margin, resize, write PNG (alpha preserved).
// Usage:  bin/trim <maxEdge> <alphaThreshold>
// Reads NUL/newline-separated  "<src>\n<dst>\n<src>\n<dst>..."  from stdin.
// Built by build-manifest.py (needs no extra tools — pure macOS ImageIO).

import Foundation
import ImageIO
import CoreGraphics

let args = CommandLine.arguments
let maxEdge = args.count > 1 ? (Double(args[1]) ?? 1000) : 1000
let alphaCut = args.count > 2 ? (Int(args[2]) ?? 8) : 8
let padFrac = 0.015

func load(_ path: String) -> CGImage? {
    guard let s = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil) else { return nil }
    return CGImageSourceCreateImageAtIndex(s, 0, nil)
}

func rgbaContext(_ w: Int, _ h: Int) -> CGContext? {
    CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
              space: CGColorSpace(name: CGColorSpace.sRGB)!,
              bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)
}

func alphaBBox(_ img: CGImage) -> CGRect? {
    let w = img.width, h = img.height
    guard let ctx = rgbaContext(w, h), let data = ctx.data else { return nil }
    ctx.draw(img, in: CGRect(x: 0, y: 0, width: w, height: h))
    let p = data.bindMemory(to: UInt8.self, capacity: w * h * 4)
    var minX = w, minY = h, maxX = -1, maxY = -1
    let step = max(1, min(w, h) / 900)   // subsample big images for speed
    var y = 0
    while y < h {
        var x = 0
        let row = y * w * 4
        while x < w {
            if Int(p[row + x * 4 + 3]) > alphaCut {
                if x < minX { minX = x }; if x > maxX { maxX = x }
                if y < minY { minY = y }; if y > maxY { maxY = y }
            }
            x += step
        }
        y += step
    }
    if maxX < 0 { return nil }
    let padX = Double(maxX - minX) * padFrac + 3, padY = Double(maxY - minY) * padFrac + 3
    let x0 = max(0, minX - Int(padX)), y0 = max(0, minY - Int(padY))
    let x1 = min(w, maxX + Int(padX) + 1), y1 = min(h, maxY + Int(padY) + 1)
    return CGRect(x: x0, y: y0, width: x1 - x0, height: y1 - y0)
}

func writePNG(_ img: CGImage, _ path: String) -> Bool {
    guard let dst = CGImageDestinationCreateWithURL(URL(fileURLWithPath: path) as CFURL,
                                                    "public.png" as CFString, 1, nil) else { return false }
    CGImageDestinationAddImage(dst, img, nil)
    return CGImageDestinationFinalize(dst)
}

// read src/dst pairs from stdin
var lines: [String] = []
while let l = readLine(strippingNewline: true) { if !l.isEmpty { lines.append(l) } }

var done = 0, failed = 0
var i = 0
while i + 1 < lines.count {
    let src = lines[i], dst = lines[i + 1]; i += 2
    guard let img = load(src) else { failed += 1; FileHandle.standardError.write("  trim FAIL (read) \(src)\n".data(using: .utf8)!); continue }
    let box = alphaBBox(img) ?? CGRect(x: 0, y: 0, width: img.width, height: img.height)
    let cropped = img.cropping(to: box) ?? img
    let cw = Double(cropped.width), ch = Double(cropped.height)
    let scale = min(1.0, maxEdge / max(cw, ch))
    let nw = max(1, Int(cw * scale)), nh = max(1, Int(ch * scale))
    guard let ctx = rgbaContext(nw, nh) else { failed += 1; continue }
    ctx.interpolationQuality = .high
    ctx.draw(cropped, in: CGRect(x: 0, y: 0, width: nw, height: nh))
    guard let out = ctx.makeImage(), writePNG(out, dst) else { failed += 1; continue }
    done += 1
}
print("  trimmed \(done) image(s)\(failed > 0 ? ", \(failed) failed" : "")")
