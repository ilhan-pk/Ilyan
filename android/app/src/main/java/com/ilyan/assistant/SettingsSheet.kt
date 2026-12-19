package com.ilyan.assistant

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SettingsSheet(vm: IlyanViewModel, voice: VoiceIo, onClose: () -> Unit) {
    val sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    ModalBottomSheet(
        onDismissRequest = onClose,
        sheetState = sheetState,
        containerColor = Mono.Near,
        contentColor = Mono.White,
    ) {
        Column(
            Modifier
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 22.dp)
                .padding(bottom = 28.dp),
        ) {
            Text("Settings", color = Mono.White, fontSize = 20.sp, fontWeight = FontWeight.SemiBold)
            Spacer(Modifier.height(16.dp))

            Row(
                Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Column(Modifier.weight(1f)) {
                    Text("Voice replies", color = Mono.White, fontSize = 15.sp)
                    Text("Speaks answers out loud clearly", color = Mono.Mute, fontSize = 12.sp)
                }
                Switch(
                    checked = vm.voiceEnabled,
                    onCheckedChange = { enabled ->
                        vm.changeVoiceEnabled(enabled)
                        if (!enabled) voice.stopSpeaking()
                    },
                    colors = SwitchDefaults.colors(
                        checkedThumbColor = Mono.Black,
                        checkedTrackColor = Mono.White,
                        uncheckedThumbColor = Mono.Mute,
                        uncheckedTrackColor = Mono.Panel,
                        uncheckedBorderColor = Mono.Line,
                    ),
                )
            }

            Spacer(Modifier.height(18.dp))
            Text(
                text = "Temperature · ${"%.2f".format(vm.sampling.temperature)}",
                color = Mono.White,
                fontSize = 14.sp,
            )
            Slider(
                value = vm.sampling.temperature,
                onValueChange = vm::updateTemperature,
                valueRange = 0f..1.5f,
                colors = SliderDefaults.colors(
                    thumbColor = Mono.White,
                    activeTrackColor = Mono.White,
                    inactiveTrackColor = Mono.Line,
                ),
            )

            Spacer(Modifier.height(8.dp))
            Text(
                text = "Top-P · ${"%.2f".format(vm.sampling.topP)}",
                color = Mono.White,
                fontSize = 14.sp,
            )
            Slider(
                value = vm.sampling.topP,
                onValueChange = vm::updateTopP,
                valueRange = 0.1f..1f,
                colors = SliderDefaults.colors(
                    thumbColor = Mono.White,
                    activeTrackColor = Mono.White,
                    inactiveTrackColor = Mono.Line,
                ),
            )

            Spacer(Modifier.height(8.dp))
            Text(
                text = "Top-K · ${vm.sampling.topK}",
                color = Mono.White,
                fontSize = 14.sp,
            )
            Slider(
                value = vm.sampling.topK.toFloat(),
                onValueChange = { vm.updateTopK(it.toInt()) },
                valueRange = 1f..100f,
                colors = SliderDefaults.colors(
                    thumbColor = Mono.White,
                    activeTrackColor = Mono.White,
                    inactiveTrackColor = Mono.Line,
                ),
            )

            Spacer(Modifier.height(8.dp))
            Text(
                text = "Min-P · ${"%.2f".format(vm.sampling.minP)}",
                color = Mono.White,
                fontSize = 14.sp,
            )
            Slider(
                value = vm.sampling.minP,
                onValueChange = vm::updateMinP,
                valueRange = 0f..0.5f,
                colors = SliderDefaults.colors(
                    thumbColor = Mono.White,
                    activeTrackColor = Mono.White,
                    inactiveTrackColor = Mono.Line,
                ),
            )

            Spacer(Modifier.height(8.dp))
            Text(
                text = "Repetition penalty · ${"%.2f".format(vm.sampling.repeatPenalty)}" +
                    if (vm.sampling.repeatPenalty <= 1.0f) " (disabled)" else "",
                color = Mono.White,
                fontSize = 14.sp,
            )
            Slider(
                value = vm.sampling.repeatPenalty,
                onValueChange = vm::updateRepeatPenalty,
                valueRange = 1.0f..1.5f,
                colors = SliderDefaults.colors(
                    thumbColor = Mono.White,
                    activeTrackColor = Mono.White,
                    inactiveTrackColor = Mono.Line,
                ),
            )

            Spacer(Modifier.height(8.dp))
            Text(
                text = "Seed · " + if (vm.sampling.seed < 0) "Random" else vm.sampling.seed.toString(),
                color = Mono.White,
                fontSize = 14.sp,
            )
            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                SelectPill(
                    text = "Random",
                    selected = vm.sampling.seed < 0,
                    onClick = { vm.updateSampling(vm.sampling.copy(seed = -1L)) },
                )
                SelectPill(
                    text = "42",
                    selected = vm.sampling.seed == 42L,
                    onClick = { vm.updateSampling(vm.sampling.copy(seed = 42L)) },
                )
            }

            Spacer(Modifier.height(8.dp))
            Text(
                text = "Max reply tokens · ${vm.maxTokens}",
                color = Mono.White,
                fontSize = 14.sp,
            )
            Slider(
                value = vm.maxTokens.toFloat(),
                onValueChange = { vm.updateMaxTokens(it.toInt()) },
                valueRange = 128f..1024f,
                colors = SliderDefaults.colors(
                    thumbColor = Mono.White,
                    activeTrackColor = Mono.White,
                    inactiveTrackColor = Mono.Line,
                ),
            )

            Spacer(Modifier.height(8.dp))
            Text("Context size", color = Mono.White, fontSize = 14.sp)
            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf(1024, 2048, 4096, 8192).forEach { size ->
                    SelectPill(
                        text = "$size",
                        selected = vm.contextSize == size,
                        onClick = { vm.updateContextSize(size) },
                    )
                }
            }
            Text(
                text = "Changing context reloads the model.",
                color = Mono.Mute,
                fontSize = 12.sp,
                modifier = Modifier.padding(top = 6.dp),
            )

            Spacer(Modifier.height(20.dp))
            Text("TOOLS", color = Mono.Mute, fontSize = 10.sp, letterSpacing = 1.4.sp)
            Spacer(Modifier.height(8.dp))
            Tools.all.forEach { tool ->
                Row(
                    Modifier.fillMaxWidth().padding(vertical = 3.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(
                        text = tool.name,
                        color = Mono.White,
                        fontSize = 13.sp,
                        fontWeight = FontWeight.Medium,
                        modifier = Modifier.fillMaxWidth(0.32f),
                    )
                    Text(
                        text = tool.description,
                        color = Mono.Mute,
                        fontSize = 12.sp,
                        modifier = Modifier.weight(1f),
                    )
                }
            }

            Spacer(Modifier.height(18.dp))
            Text("System prompt", color = Mono.White, fontSize = 14.sp)
            Spacer(Modifier.height(8.dp))
            OutlinedTextField(
                value = vm.systemPrompt,
                onValueChange = vm::updateSystemPrompt,
                modifier = Modifier.fillMaxWidth(),
                minLines = 3,
                textStyle = TextStyle(color = Mono.White, fontSize = 13.sp, lineHeight = 19.sp),
                colors = OutlinedTextFieldDefaults.colors(
                    focusedTextColor = Mono.White,
                    unfocusedTextColor = Mono.White,
                    cursorColor = Mono.White,
                    focusedBorderColor = Mono.White,
                    unfocusedBorderColor = Mono.Line,
                    focusedLabelColor = Mono.Mute,
                    unfocusedLabelColor = Mono.Mute,
                ),
            )

            Spacer(Modifier.height(20.dp))
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.Center) {
                PrimaryPill(text = "Done", onClick = onClose)
            }
        }
    }
}
