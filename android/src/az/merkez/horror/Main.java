package az.merkez.horror;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.webkit.*;
import android.widget.FrameLayout;

/** Opens the live game, so new episodes arrive without a new APK. */
public class Main extends Activity {
  static final String HOST = "taghiyevalimt-png.github.io", PATH = "/M-rk-z-Horror/", HOME = "https://" + HOST + PATH;
  WebView web;

  @Override protected void onCreate(Bundle b) {
    super.onCreate(b);
    getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    FrameLayout box = new FrameLayout(this);
    box.setBackgroundColor(Color.rgb(5, 11, 13));
    web = new WebView(this);
    web.setBackgroundColor(Color.rgb(5, 11, 13));
    box.addView(web, new FrameLayout.LayoutParams(-1, -1));
    if (Build.VERSION.SDK_INT >= 30) box.setOnApplyWindowInsetsListener((v, i) -> {
      Insets s = i.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
      v.setPadding(s.left, s.top, s.right, s.bottom);
      return WindowInsets.CONSUMED;
    });
    if (Build.VERSION.SDK_INT >= 30) getWindow().setDecorFitsSystemWindows(false);
    setContentView(box);
    WebSettings w = web.getSettings();
    w.setJavaScriptEnabled(true);
    w.setDomStorageEnabled(true);
    w.setMediaPlaybackRequiresUserGesture(false);
    w.setAllowFileAccess(false);
    w.setAllowContentAccess(false);
    w.setTextZoom(100);
    w.setUserAgentString(w.getUserAgentString() + " MerkezHorrorApp/1");
    web.setWebViewClient(new WebViewClient() {
      @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
        Uri u = r.getUrl();
        if ("https".equals(u.getScheme()) && HOST.equals(u.getHost()) && String.valueOf(u.getPath()).startsWith(PATH)) return false;
        if ("https".equals(u.getScheme())) try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception e) { }
        return true;
      }
      @Override public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
        if (r.isForMainFrame()) v.loadDataWithBaseURL(null, "<html lang=az><meta name=viewport content='width=device-width'><body style='background:#050b0d;color:#f3efe2;font:18px sans-serif;display:grid;place-content:center;text-align:center;height:90vh;margin:20px'><h2>İnternet yoxdur</h2><p>Bağlantını yoxla və yenidən cəhd et.</p><a href='" + HOME + "' style='background:#d6382c;color:#fff;padding:16px;border-radius:10px;text-decoration:none;font-weight:700'>Yenidən cəhd et</a>", "text/html", "utf-8", null);
      }
    });
    web.loadUrl(HOME);
  }

  @Override protected void onPause() { web.onPause(); super.onPause(); }
  @Override protected void onResume() { super.onResume(); web.onResume(); }
  @Override protected void onDestroy() { ((FrameLayout) web.getParent()).removeView(web); web.destroy(); super.onDestroy(); }
}
