import UIKit
import WebKit
import Capacitor

/* 7/12, l'utente: "il gioco va nuovamente sotto il notch e rimane tagliato anche in basso dove curva". Con iOS 27.2 il WKWebView può dare
   env(safe-area-inset-*) = 0 anche con viewport-fit=cover (regressione segnalata ad Apple, solo sui telefoni veri). L'app passa alla pagina
   i bordi sicuri veri di UIKit (--nat-sat, --nat-sab, --nat-sal, --nat-sar): subito alla pagina aperta e, con uno script, a quelle che si
   aprono dopo; la pagina usa il più grande fra questi ed env(). */
class StelladropViewController: CAPBridgeViewController {
    private var lastJS = ""

    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        pushInsets()
    }

    override func viewSafeAreaInsetsDidChange() {
        super.viewSafeAreaInsetsDidChange()
        pushInsets()
    }

    override func viewDidLayoutSubviews() {
        super.viewDidLayoutSubviews()
        pushInsets()
    }

    private func pushInsets() {
        guard let wv = webView else { return }
        let a = view.safeAreaInsets
        let b = view.window?.safeAreaInsets ?? .zero
        let t = max(a.top, b.top), bo = max(a.bottom, b.bottom), l = max(a.left, b.left), r = max(a.right, b.right)
        /* 7/12: build di TestFlight (ricevuta di prova): nel gioco video di prova di Google, così i video si provano senza toccare quelli veri */
        let tf = Bundle.main.appStoreReceiptURL?.lastPathComponent == "sandboxReceipt"
        let js = "(function(){window.__natTF=\(tf ? "true" : "false");var e=document.documentElement;if(!e)return;var s=e.style;" +
            "s.setProperty('--nat-sat','\(t)px');s.setProperty('--nat-sab','\(bo)px');" +
            "s.setProperty('--nat-sal','\(l)px');s.setProperty('--nat-sar','\(r)px');" +
            "window.__natInsets=[\(t),\(bo),\(l),\(r)];window.dispatchEvent(new Event('resize'));})();"
        if js == lastJS { return }
        lastJS = js
        wv.evaluateJavaScript(js, completionHandler: nil)
        wv.configuration.userContentController.addUserScript(WKUserScript(source: js, injectionTime: .atDocumentEnd, forMainFrameOnly: true))
    }
}

class SceneDelegate: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?

    func scene(_ scene: UIScene, willConnectTo session: UISceneSession, options connectionOptions: UIScene.ConnectionOptions) {
        guard let windowScene = scene as? UIWindowScene else { return }

        window = UIWindow(windowScene: windowScene)
        window?.rootViewController = StelladropViewController()
        window?.makeKeyAndVisible()

        SceneDelegateProxy.shared.scene(scene, willConnectTo: session, options: connectionOptions)
    }

    func scene(_ scene: UIScene, openURLContexts URLContexts: Set<UIOpenURLContext>) {
        SceneDelegateProxy.shared.scene(scene, openURLContexts: URLContexts)
    }

    func scene(_ scene: UIScene, continue userActivity: NSUserActivity) {
        SceneDelegateProxy.shared.scene(scene, continue: userActivity)
    }
}
