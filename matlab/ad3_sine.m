function [message, ok] = ad3_sine(action)
% Start or stop the 500 kHz sine inside the open WaveForms window.
    ok = false;
    exe = "C:\Program Files\Digilent\WaveForms3\WaveForms.exe";
    if ~isfile(exe)
        message = "WaveForms is not installed.";
        return
    end
    here = fileparts(mfilename("fullpath"));
    if action == "stop"
        if ~waveforms_open()
            message = "Wavegen 1 is off.";
            ok = true;
            return
        end
        launch(exe, fullfile(here, "waveforms_stop.js"));
        message = "Wavegen 1 stopped. The scope stays open.";
        ok = true;
        return
    end
    launch(exe, fullfile(here, "waveforms_test.js"));
    message = "Sine 500 kHz, 1 V, wavegen 1. Look at the WaveForms scope.";
    ok = true;
end

function launch(exe, script)
    cmd = sprintf('cmd /c start "" "%s" -app 0 -script "%s"', exe, script);
    system(cmd);
end

function open = waveforms_open()
    [~, listed] = system('tasklist /FI "IMAGENAME eq WaveForms.exe" /NH');
    open = contains(listed, "WaveForms.exe");
end
