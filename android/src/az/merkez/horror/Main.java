package az.merkez.horror;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.webkit.*;
import android.widget.FrameLayout;

/** Opens the live game, so new episodes arrive without a new APK. */
public class Main extends Activity {
  static final String HOST = "taghiyevalimt-png.github.io", PATH = "/M-rk-z-Horror/", HOME = "https://" + HOST + PATH;
  static final String ERROR = "<!DOCTYPE html><html lang=az><meta charset=utf-8><meta name=viewport content='width=device-width'><body style='background:#050b0d;color:#f3efe2;font:18px sans-serif;text-align:center;margin:30vh 24px 0'><h2>İnternet yoxdur</h2><p>Bağlantını yoxla və yenidən cəhd et.</p><p style='margin-top:36px'><a href='" + HOME + "' style='background:#d6382c;color:#fff;padding:16px 22px;border-radius:10px;text-decoration:none;font-weight:700'>Yenidən cəhd et</a>";
  WebView web;
  FrameLayout box;
  OldNet old;

  @Override protected void onCreate(Bundle b) {
    super.onCreate(b);
    getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    if (Build.VERSION.SDK_INT < 24) try { old = new OldNet(getApplicationContext()); } catch (Exception e) { }
    box = new FrameLayout(this);
    box.setBackgroundColor(Color.rgb(5, 11, 13));
    if (Build.VERSION.SDK_INT >= 30) {
      box.setOnApplyWindowInsetsListener((v, i) -> {
        Insets s = i.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
        v.setPadding(s.left, s.top, s.right, s.bottom);
        return WindowInsets.CONSUMED;
      });
      getWindow().setDecorFitsSystemWindows(false);
    }
    setContentView(box);
    open();
  }

  static boolean ours(Uri u) {
    return "https".equals(u.getScheme()) && HOST.equals(u.getHost()) && String.valueOf(u.getPath()).startsWith(PATH);
  }

  void open() {
    web = new WebView(this);
    web.setBackgroundColor(Color.rgb(5, 11, 13));
    box.addView(web, new FrameLayout.LayoutParams(-1, -1));
    WebSettings w = web.getSettings();
    w.setJavaScriptEnabled(true);
    w.setDomStorageEnabled(true);
    w.setMediaPlaybackRequiresUserGesture(false);
    w.setAllowFileAccess(false);
    w.setAllowContentAccess(false);
    w.setTextZoom(100);
    w.setUserAgentString(w.getUserAgentString() + " MerkezHorrorApp/2");
    web.setWebViewClient(new Client());
    web.loadUrl(HOME);
  }

  final class Client extends WebViewClient {
    boolean leave(Uri u) {
      if (ours(u)) return false;
      if ("https".equals(u.getScheme())) try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception e) { }
      return true;
    }
    void error(WebView v) { v.loadDataWithBaseURL(null, ERROR, "text/html", "utf-8", null); }

    @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) { return leave(r.getUrl()); }
    @SuppressWarnings("deprecation") @Override public boolean shouldOverrideUrlLoading(WebView v, String u) { return leave(Uri.parse(u)); }
    @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
      return old != null && "GET".equals(r.getMethod()) && ours(r.getUrl()) ? old.load(r, ERROR) : null;
    }
    @Override public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) { if (r.isForMainFrame()) error(v); }
    @SuppressWarnings("deprecation") @Override public void onReceivedError(WebView v, int code, String text, String url) { if (Build.VERSION.SDK_INT < 23) error(v); }
    @Override public void onReceivedHttpError(WebView v, WebResourceRequest r, WebResourceResponse e) { if (r.isForMainFrame()) error(v); }
    @Override public void onReceivedSslError(WebView v, SslErrorHandler h, android.net.http.SslError e) {
      h.cancel();
      if (ours(Uri.parse(String.valueOf(e.getUrl()))) && v.getProgress() < 100 && v.getTitle() == null) error(v);
    }
    /** the system stopped the browser process, usually because memory ran out: open the game again, it remembers the place */
    @Override public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) {
      if (v == web) { drop(); open(); }
      return true;
    }
  }

  void drop() {
    if (web == null) return;
    WebView w = web;
    web = null;
    if (w.getParent() != null) ((ViewGroup) w.getParent()).removeView(w);
    w.destroy();
  }

  /**
   * The game keeps one history step while an episode runs: Back opens its menu. From the menu it only puts the app away, like Home:
   * the browser of Android 7 stays black when it is closed and opened again in the same process.
   */
  @SuppressWarnings("deprecation") @Override public void onBackPressed() {
    if (web != null && web.canGoBack() && ours(Uri.parse(String.valueOf(web.getUrl())))) web.goBack(); else if (!moveTaskToBack(true)) super.onBackPressed();
  }

  /** the browser of Android 5 does not tell the page that the app is out of sight */
  void away(boolean x) { if (web != null) web.evaluateJavascript("window.appAway&&appAway(" + x + ")", null); }

  @Override protected void onPause() { away(true); if (web != null) web.onPause(); super.onPause(); }
  @Override protected void onResume() { super.onResume(); if (web != null) web.onResume(); away(false); }
  @Override protected void onDestroy() {
    drop();
    super.onDestroy();
    if (Build.VERSION.SDK_INT < 26) android.os.Process.killProcess(android.os.Process.myPid());
  }
}
