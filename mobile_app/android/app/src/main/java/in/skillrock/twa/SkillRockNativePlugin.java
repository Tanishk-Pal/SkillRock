package in.skillrock.twa;

import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.StatFs;
import android.provider.Settings;
import androidx.core.content.FileProvider;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import java.io.File;

@CapacitorPlugin(name = "SkillRockNative")
public class SkillRockNativePlugin extends Plugin {

    @PluginMethod
    public void openLocalFile(PluginCall call) {
        String relativePath = call.getString("relativePath", "");
        String mimeType = call.getString("mimeType", "application/pdf");
        if (relativePath == null || relativePath.trim().isEmpty()) {
            call.reject("Missing relativePath");
            return;
        }
        try {
            File target = new File(getContext().getFilesDir(), relativePath);
            if (!target.exists()) {
                call.reject("Saved file not found on device: " + relativePath);
                return;
            }
            Uri contentUri = FileProvider.getUriForFile(
                getContext(),
                getContext().getPackageName() + ".fileprovider",
                target
            );
            Intent viewIntent = new Intent(Intent.ACTION_VIEW);
            viewIntent.setDataAndType(contentUri, mimeType);
            viewIntent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
            getContext().startActivity(viewIntent);
            JSObject ret = new JSObject();
            ret.put("opened", true);
            call.resolve(ret);
        } catch (Exception ex) {
            call.reject("Unable to open local file: " + ex.getMessage(), ex);
        }
    }

    @PluginMethod
    public void getDeviceDiagnostics(PluginCall call) {
        try {
            StatFs stat = new StatFs(getContext().getFilesDir().getAbsolutePath());
            long availableBytes = stat.getAvailableBytes();
            long totalBytes = stat.getTotalBytes();
            JSObject ret = new JSObject();
            ret.put("freeMb", Math.round(availableBytes / (1024.0 * 1024.0)));
            ret.put("totalMb", Math.round(totalBytes / (1024.0 * 1024.0)));
            ret.put("androidVersion", Build.VERSION.RELEASE);
            ret.put("sdkInt", Build.VERSION.SDK_INT);
            ret.put("model", Build.MANUFACTURER + " " + Build.MODEL);
            call.resolve(ret);
        } catch (Exception ex) {
            call.reject("Diagnostics failed: " + ex.getMessage(), ex);
        }
    }

    @PluginMethod
    public void openNotificationSettings(PluginCall call) {
        try {
            Intent intent = new Intent();
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                intent.setAction(Settings.ACTION_APP_NOTIFICATION_SETTINGS);
                intent.putExtra(Settings.EXTRA_APP_PACKAGE, getContext().getPackageName());
            } else {
                intent.setAction(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
                intent.setData(Uri.fromParts("package", getContext().getPackageName(), null));
            }
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            getContext().startActivity(intent);
            call.resolve();
        } catch (Exception ex) {
            call.reject("Could not open settings: " + ex.getMessage(), ex);
        }
    }
}
