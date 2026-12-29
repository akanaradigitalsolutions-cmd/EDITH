import AppKit
@preconcurrency import ScreenCaptureKit
import Vision

// Only fixed workflow labels cross into the dashboard. No raw OCR, pixels or audio.
enum Workflow {
    static let themes = [
        ("Booking.com", ["booking.com", "booking extranet"]),
        ("Agoda", ["agoda", "ycs"]),
        ("Google Ads", ["google ads"]),
        ("Meta Ads", ["ads manager", "pengelola iklan"]),
        ("Canva", ["canva"]),
        ("Check availability", ["availability", "ketersediaan", "check-in", "check-out"]),
        ("Compare room rates", ["room rate", "harga kamar", "rate plan", "tarif kamar", "price per night"]),
        ("Review promotions", ["promotion", "promosi", "discount", "diskon"]),
        ("Review photos", ["upload photo", "photos", "gallery", "unggah foto", "galeri"]),
        ("Review campaigns", ["campaign", "kampanye"]),
        ("Review audiences", ["audience", "pemirsa"]),
        ("Review ad creative", ["ad creative", "headline", "primary text", "materi iklan"]),
        ("Check budget", ["budget", "anggaran"]),
        ("Review performance", ["clicks", "impressions", "conversions", "roas", "tayangan", "konversi"])
    ]
    static func labels(_ text:String) -> [String] {
        let lower = text.lowercased()
        return themes.compactMap { title, terms in terms.contains(where: lower.contains) ? title : nil }
    }
}

final class Frames: NSObject, SCStreamOutput, SCStreamDelegate {
    let send: ([String]?) -> Void
    private var last = -Double.infinity
    init(_ send:@escaping ([String]?) -> Void) { self.send=send }
    func stream(_ stream:SCStream, didStopWithError error:Error) { send(nil) }
    func stream(_ stream:SCStream, didOutputSampleBuffer sample:CMSampleBuffer, of type:SCStreamOutputType) {
        let now=ProcessInfo.processInfo.systemUptime
        guard type == .screen, now-last >= 3.8, sample.isValid, let image=sample.imageBuffer else {return}
        last=now
        let request=VNRecognizeTextRequest()
        request.recognitionLevel = .fast
        request.usesLanguageCorrection=false
        do {
            try VNImageRequestHandler(cvPixelBuffer:image).perform([request])
            let text=(request.results ?? []).compactMap{$0.topCandidates(1).first?.string}.joined(separator:"\n")
            send(Workflow.labels(text))
        } catch {send(nil)}
    }
}

@MainActor
final class Learning: NSObject, SCContentSharingPickerObserver {
    var update: (String,[String]) -> Void = {_,_ in}
    private var session: UUID?
    private var stream:SCStream?
    private var frames:Frames?
    private var timeout:Timer?
    private let picker=SCContentSharingPicker.shared
    func choose() {
        guard session == nil else {return}
        session=UUID()
        var config=SCContentSharingPickerConfiguration()
        config.allowedPickerModes = .singleWindow
        config.allowsChangingSelectedContent=false
        config.excludedBundleIDs=["local.edith.desktop"]
        picker.defaultConfiguration=config
        picker.add(self)
        picker.isActive=true
        update("choosing",[])
        picker.present(using:.window)
    }
    func stop(_ reason:String="stopped") {
        guard session != nil else {return}
        session=nil
        timeout?.invalidate()
        picker.remove(self)
        picker.isActive=false
        stream?.stopCapture(completionHandler:nil)
        stream=nil
        frames=nil
        update(reason,[])
    }
    nonisolated func contentSharingPicker(_ picker:SCContentSharingPicker, didCancelFor stream:SCStream?) {
        DispatchQueue.main.async {self.stop("cancelled")}
    }
    nonisolated func contentSharingPickerStartDidFailWithError(_ error:Error) {
        DispatchQueue.main.async {self.stop("error")}
    }
    nonisolated func contentSharingPicker(_ picker:SCContentSharingPicker, didUpdateWith filter:SCContentFilter, for stream:SCStream?) {
        DispatchQueue.main.async {self.begin(filter)}
    }
    private func begin(_ filter:SCContentFilter) {
        guard let id=session, stream==nil else {return}
        guard filter.style == .window else {stop("error");return}
        let config=SCStreamConfiguration()
        let size=filter.contentRect.size
        let scale=min(1.5,1600/max(1,size.width),1200/max(1,size.height))
        config.width=max(2,Int(size.width*scale))
        config.height=max(2,Int(size.height*scale))
        config.minimumFrameInterval=CMTime(seconds:4,preferredTimescale:600)
        config.showsCursor=false
        config.capturesAudio=false
        let output=Frames { labels in
            DispatchQueue.main.async {
                guard self.session==id else {return}
                if let labels { self.update("watching",labels) } else { self.stop("error") }
            }
        }
        let capture=SCStream(filter:filter,configuration:config,delegate:output)
        frames=output
        stream=capture
        do {
            try capture.addStreamOutput(output,type:.screen,sampleHandlerQueue:DispatchQueue(label:"local.edith.vision"))
            update("watching",[])
            timeout=Timer.scheduledTimer(withTimeInterval:600,repeats:false){_ in
                DispatchQueue.main.async {if self.session==id {self.stop("timeout")}}
            }
            capture.startCapture { error in
                if error != nil {DispatchQueue.main.async {if self.session==id {self.stop("error")}}}
            }
        } catch {stop("error")}
    }
}
