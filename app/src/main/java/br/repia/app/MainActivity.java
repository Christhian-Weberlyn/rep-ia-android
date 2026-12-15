package br.repia.app;

import android.app.Activity;
import android.os.Bundle;
import android.view.KeyEvent;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

import java.net.Socket;

public class MainActivity extends Activity {
    private WebView webView;
    private static final int PORTA = 8765;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        if (!Python.isStarted()) {
            Python.start(new AndroidPlatform(this));
        }
        // Sobe o servidor Python local (thread daemon dentro do Python)
        Python.getInstance().getModule("android_main").callAttr("iniciar");

        webView = new WebView(this);
        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        webView.setWebViewClient(new WebViewClient());
        setContentView(webView);

        // Espera a porta abrir antes de carregar
        new Thread(() -> {
            for (int i = 0; i < 100; i++) {
                try (Socket s = new Socket("127.0.0.1", PORTA)) {
                    break;
                } catch (Exception e) {
                    try { Thread.sleep(100); } catch (InterruptedException ignored) {}
                }
            }
            runOnUiThread(() -> webView.loadUrl("http://127.0.0.1:" + PORTA + "/"));
        }).start();
    }

    @Override
    public boolean onKeyDown(int keyCode, KeyEvent event) {
        if (keyCode == KeyEvent.KEYCODE_BACK && webView != null && webView.canGoBack()) {
            webView.goBack();
            return true;
        }
        return super.onKeyDown(keyCode, event);
    }
}
