import Foundation
import Vision
import ImageIO

let data = FileHandle.standardInput.readDataToEndOfFile()
guard let source = CGImageSourceCreateWithData(data as CFData, nil),
      let image = CGImageSourceCreateImageAtIndex(source, 0, nil),
      image.width * image.height < 24000000 else { exit(1) }
let scan = VNRecognizeTextRequest()
scan.recognitionLevel = .accurate
scan.usesLanguageCorrection = false
try VNImageRequestHandler(cgImage:image).perform([scan])
for item in scan.results ?? [] {
    if let line = item.topCandidates(1).first {
        print(line.string)
    }
}
