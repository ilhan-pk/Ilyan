package com.ilyan.agent

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.core.view.WindowCompat
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.ilyan.agent.ui.IlyanApp
import com.ilyan.agent.ui.IlyanTheme

class MainActivity : ComponentActivity() {
    private val viewModel: MainViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            val state by viewModel.ui.collectAsStateWithLifecycle()
            val themeMode = state.settings.themeMode
            LaunchedEffect(themeMode) {
                // Light themes need dark status/navigation bar icons.
                WindowCompat.getInsetsController(window, window.decorView).apply {
                    val darkIcons = themeMode != ThemeMode.DARK
                    isAppearanceLightStatusBars = darkIcons
                    isAppearanceLightNavigationBars = darkIcons
                }
            }
            IlyanTheme(themeMode = themeMode) {
                IlyanApp(viewModel)
            }
        }
    }
}
