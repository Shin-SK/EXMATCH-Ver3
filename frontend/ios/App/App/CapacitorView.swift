import SwiftUI
import UIKit
import Capacitor

public struct CapacitorView: UIViewControllerRepresentable {
    public func makeUIViewController(context: Context) -> CAPBridgeViewController {
        let vc = CAPBridgeViewController()
        vc.view.backgroundColor = .white
        return vc
    }

    public func updateUIViewController(_ vc: CAPBridgeViewController, context: Context) {
        vc.view.backgroundColor = .white
        vc.webView?.backgroundColor = .white
        vc.webView?.scrollView.backgroundColor = .white
        vc.webView?.scrollView.bounces = false
    }
}
