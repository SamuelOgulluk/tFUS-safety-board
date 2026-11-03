open("Scope")
open("Wavegen")
for (var i = 0; i < 20 && (typeof Wavegen === "undefined" || typeof Scope === "undefined"); i++) wait(0.25)
Wavegen.Channel1.Mode.text = "Simple"
Wavegen.Channel1.Simple.Type.text = "Sine"
Wavegen.Channel1.Simple.Frequency.value = 500e3
Wavegen.Channel1.Simple.Amplitude.value = 1
Wavegen.Channel1.Simple.Offset.value = 0
Wavegen.Channel1.enable = true
Wavegen.run()
Scope.Trigger.Trigger.text = "Auto"
Scope.Trigger.Source.text = "Wavegen 1"
Scope.Time.Base.value = 1e-6
Scope.Channel1.checked = true
Scope.Channel1.Range.value = 0.5
Scope.Wavegen1.checked = true
Scope.Wavegen1.Range.value = 0.5
Scope.run()
Scope.window.show()
Scope.window.raise()
