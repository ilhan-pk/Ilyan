package com.ilyan.assistant;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;

/** Launches the system document picker and copies the chosen model into app storage. */
public class PickerActivity extends Activity {
    private static final int REQ = 4321;
    private boolean launched = false;
    private boolean done = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        if (launched) return;
        launched = true;
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("*/*");
        i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, false);
        try {
            startActivityForResult(i, REQ);
        } catch (Throwable t) {
            done = true;
            Bridge.onPicked(null, null, "Could not open file picker: " + t.getMessage());
            finish();
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode != REQ || done) return;
        done = true;
        if (resultCode == RESULT_OK && data != null && data.getData() != null) {
            final Uri uri = data.getData();
            final Context ctx = getApplicationContext();
            new Thread(new Runnable() {
                @Override public void run() {
                    try {
                        String[] result = Bridge.copyUri(ctx, uri);
                        Bridge.onPicked(result[0], result[1], null);
                    } catch (Throwable t) {
                        Bridge.onPicked(null, null, "Could not open model: " + t.getMessage());
                    }
                    runOnUiThread(new Runnable() {
                        @Override public void run() { finish(); }
                    });
                }
            }).start();
        } else {
            Bridge.onPicked(null, null, null);
            finish();
        }
    }

    @Override
    protected void onDestroy() {
        if (!done) {
            done = true;
            Bridge.onPicked(null, null, null);
        }
        super.onDestroy();
    }
}
