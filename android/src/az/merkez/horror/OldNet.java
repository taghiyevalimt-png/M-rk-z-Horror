package az.merkez.horror;

import android.content.Context;
import android.net.http.HttpResponseCache;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import java.io.*;
import java.net.*;
import java.security.KeyStore;
import java.security.cert.*;
import java.util.*;
import javax.net.ssl.*;

/**
 * Android 5 and 6 only. Their list of certificate authorities is too old for GitHub's certificate and an app cannot extend it for the
 * WebView. So the app downloads the game's own files itself, with full certificate checks: system authorities or the public roots in res/raw.
 */
final class OldNet {
  private final SSLSocketFactory ssl;

  OldNet(Context c) throws Exception {
    KeyStore ks = KeyStore.getInstance(KeyStore.getDefaultType());
    ks.load(null, null);
    CertificateFactory f = CertificateFactory.getInstance("X.509");
    for (int id : new int[] {R.raw.isrg_x1, R.raw.isrg_x2, R.raw.usertrust_rsa, R.raw.usertrust_ecc, R.raw.digicert_g2, R.raw.isrg_yr, R.raw.gts_r1, R.raw.gts_r4}) {
      InputStream in = c.getResources().openRawResource(id);
      try { ks.setCertificateEntry("r" + id, f.generateCertificate(in)); } finally { in.close(); }
    }
    final X509TrustManager sys = manager(null), own = manager(ks);
    SSLContext x = SSLContext.getInstance("TLS");
    x.init(null, new TrustManager[] {new X509TrustManager() {
      @Override public void checkClientTrusted(X509Certificate[] a, String t) throws CertificateException { throw new CertificateException(); }
      @Override public void checkServerTrusted(X509Certificate[] a, String t) throws CertificateException {
        try { sys.checkServerTrusted(a, t); } catch (CertificateException e) { own.checkServerTrusted(a, t); }
      }
      @Override public X509Certificate[] getAcceptedIssuers() { return new X509Certificate[0]; }
    }}, null);
    ssl = x.getSocketFactory();
    try { if (HttpResponseCache.getInstalled() == null) HttpResponseCache.install(new File(c.getCacheDir(), "game"), 40L << 20); } catch (IOException e) { }
  }

  private static X509TrustManager manager(KeyStore k) throws Exception {
    TrustManagerFactory t = TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm());
    t.init(k);
    for (TrustManager m : t.getTrustManagers()) if (m instanceof X509TrustManager) return (X509TrustManager) m;
    throw new IllegalStateException();
  }

  /** Runs on a WebView worker thread. The host name is checked by HttpsURLConnection itself. */
  WebResourceResponse load(WebResourceRequest r, String errorPage) {
    try {
      HttpsURLConnection c = (HttpsURLConnection) new URL(r.getUrl().toString()).openConnection();
      c.setSSLSocketFactory(ssl);
      c.setInstanceFollowRedirects(false);
      c.setConnectTimeout(15000);
      c.setReadTimeout(20000);
      String ua = r.getRequestHeaders().get("User-Agent");
      if (ua != null) c.setRequestProperty("User-Agent", ua);
      int code = c.getResponseCode();
      if (code != 200) { c.disconnect(); return fail(r, errorPage, code >= 400 ? code : 502); }
      String type = c.getContentType();
      if (type == null) type = "application/octet-stream";
      Map<String, String> h = new HashMap<>();
      h.put("Cache-Control", "no-store");
      return new WebResourceResponse(type.split(";")[0].trim(), type.contains("charset") || type.startsWith("text/") ? "utf-8" : null, 200, "OK", h, c.getInputStream());
    } catch (Exception e) {
      return fail(r, errorPage, 503);
    }
  }

  private static WebResourceResponse fail(WebResourceRequest r, String errorPage, int code) {
    byte[] b = new byte[0];
    try { if (r.isForMainFrame()) b = errorPage.getBytes("UTF-8"); } catch (UnsupportedEncodingException e) { }
    return new WebResourceResponse("text/html", "utf-8", r.isForMainFrame() ? 200 : code, r.isForMainFrame() ? "OK" : "Error", new HashMap<String, String>(), new ByteArrayInputStream(b));
  }
}
