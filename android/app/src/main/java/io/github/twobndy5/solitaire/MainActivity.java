package io.github.twobndy5.solitaire;

import android.os.Bundle;
import android.view.View;

import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowCompat;
import androidx.core.view.WindowInsetsCompat;
import androidx.core.view.WindowInsetsControllerCompat;

import com.google.androidgamesdk.GameActivity;

/**
 * Runs the game (the Rust library named in the manifest), kept clear of the status bar and any
 * camera cutout.
 */
public class MainActivity extends GameActivity {
    static {
        System.loadLibrary("solitaire");
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        // Apps draw edge to edge, under the system bars and the camera cutout. Pad the game in
        // to the area they leave free, so nothing (like the top bar's buttons) hides behind them.
        View content = findViewById(android.R.id.content);
        ViewCompat.setOnApplyWindowInsetsListener(content, (view, insets) -> {
            Insets safe = insets.getInsets(
                    WindowInsetsCompat.Type.systemBars() | WindowInsetsCompat.Type.displayCutout());
            view.setPadding(safe.left, safe.top, safe.right, safe.bottom);
            // Pass the insets on, so GameActivity still sees them.
            return insets;
        });
        // Light status bar icons, to show on the dark felt behind them.
        insetsController().setAppearanceLightStatusBars(false);
        hideNavigationBar();
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) {
            hideNavigationBar();
        }
    }

    private WindowInsetsControllerCompat insetsController() {
        return WindowCompat.getInsetsController(getWindow(), getWindow().getDecorView());
    }

    /**
     * Hides the navigation bar (a swipe from the edge shows it for a moment). The status bar stays,
     * as a strip across the top where the camera usually sits.
     */
    private void hideNavigationBar() {
        WindowInsetsControllerCompat controller = insetsController();
        controller.setSystemBarsBehavior(
                WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
        controller.hide(WindowInsetsCompat.Type.navigationBars());
    }
}
