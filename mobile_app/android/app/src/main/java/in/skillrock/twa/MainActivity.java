package in.skillrock.twa;

import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.os.Build;
import android.os.Bundle;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(SkillRockNativePlugin.class);
        super.onCreate(savedInstanceState);
        createSkillRockNotificationChannels();
    }

    private void createSkillRockNotificationChannels() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationManager manager = getSystemService(NotificationManager.class);
            if (manager == null) return;

            NotificationChannel examChannel = new NotificationChannel(
                "skillrock_exams",
                "Exam & Unit Test Reminders",
                NotificationManager.IMPORTANCE_HIGH
            );
            examChannel.setDescription("Alerts before scheduled college unit tests and assessments.");
            examChannel.enableVibration(true);
            manager.createNotificationChannel(examChannel);

            NotificationChannel studyChannel = new NotificationChannel(
                "skillrock_study",
                "Daily Study & StudyHub Reminders",
                NotificationManager.IMPORTANCE_DEFAULT
            );
            studyChannel.setDescription("Daily study streak and StudyHub offline reading reminders.");
            manager.createNotificationChannel(studyChannel);
        }
    }
}
