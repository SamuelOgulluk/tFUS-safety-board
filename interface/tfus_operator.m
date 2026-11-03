classdef tfus_operator < matlab.apps.AppBase
    % Single-screen tFUS safety console: FDA limits in water, emission interlocks, MBN in its own tab.

    properties (Access = public)
        UIFigure matlab.ui.Figure
        Mbn
    end

    properties (Access = private)
        GuiRoot
        MbnRoot
        Limits
        Clock
        Result
        State
        ThemeName = "light"
        Colors
        Subject
        Operator
        PhaseLabel
        ThemeButton
        Probe
        F0
        Drive
        Sens
        Prf
        Pulse
        DutyRead
        Duration
        PulsesRead
        Margin
        Hydrophone
        CalDate
        Tiles
        Thresholds
        Verdict
        Lights
        EstopButton
        FaultThermal
        FaultOver
        Hero
        ProgressRead
        TestButton
        TestRead
        TestOn = false
        MbnInfo
        LogArea
        MbnHost
        TargetDrop
        MbnStatus
    end

    methods (Access = public)
        function app = tfus_operator
            here = fileparts(mfilename("fullpath"));
            app.GuiRoot = fileparts(here);
            app.MbnRoot = fullfile(app.GuiRoot, "vendor", "tFUS_neuronavigation");
            addpath(here);
            addpath(app.MbnRoot);
            app.Limits = jsondecode(fileread(fullfile(app.GuiRoot, "safety", "fda_limits.json")));
            app.State = tfus_operator.blankState();
            app.createShell();
            app.embedMbn();
            app.applyTheme("light");
            app.Clock = timer("ExecutionMode", "fixedSpacing", "Period", 0.2, "TimerFcn", @(~, ~) app.onTick());
            start(app.Clock);
            registerApp(app, app.UIFigure);
            app.UIFigure.Visible = "on";
            app.log("Console ready. " + app.Limits.source + ".");
            if nargout == 0
                clear app
            end
        end

        function delete(app)
            ad3_sine("stop");
            if ~isempty(app.Clock) && isvalid(app.Clock)
                stop(app.Clock);
                delete(app.Clock);
            end
            if ~isempty(app.Mbn) && isvalid(app.Mbn)
                delete(app.Mbn);
            end
            if ~isempty(app.UIFigure) && isvalid(app.UIFigure)
                delete(app.UIFigure);
            end
        end
    end

    methods (Access = private)
        function createShell(app)
            app.UIFigure = uifigure("Visible", "off");
            app.UIFigure.Position = [40 40 1520 940];
            app.UIFigure.Name = "tFUS safety console";
            app.UIFigure.CloseRequestFcn = @(~, ~) delete(app);
            root = uigridlayout(app.UIFigure, [2 1]);
            root.RowHeight = {54, "1x"};
            root.Padding = [0 0 0 0];
            root.RowSpacing = 0;
            root.UserData = "page";
            app.buildHeader(root);
            tabs = uitabgroup(root);
            tabs.Layout.Row = 2;
            safety = uitab(tabs, "Title", "Safety");
            safety.UserData = "page";
            mbn = uitab(tabs, "Title", "Neuronavigation (MBN)");
            mbn.UserData = "page";
            app.buildSafety(safety);
            app.buildMbnTab(mbn);
        end

        function buildHeader(app, root)
            bar = uigridlayout(root, [1 7]);
            bar.Layout.Row = 1;
            bar.ColumnWidth = {64, 260, 130, 130, "1x", 150, 80};
            bar.Padding = [12 8 12 8];
            bar.UserData = "page";
            mark = uilabel(bar, "Text", "tFUS", "FontWeight", "bold", "HorizontalAlignment", "center");
            mark.UserData = "mark";
            title = uilabel(bar, "Text", "Safety console", "FontSize", 18, "FontWeight", "bold");
            title.Layout.Column = 2;
            title.UserData = "title";
            app.Subject = uieditfield(bar, "text", "Placeholder", "Subject (report only)");
            app.Subject.Layout.Column = 3;
            app.Subject.UserData = "field";
            app.Operator = uieditfield(bar, "text", "Placeholder", "Operator");
            app.Operator.Layout.Column = 4;
            app.Operator.UserData = "field";
            app.PhaseLabel = uilabel(bar, "Text", "STANDBY", "FontWeight", "bold", "HorizontalAlignment", "center");
            app.PhaseLabel.Layout.Column = 6;
            app.PhaseLabel.UserData = "skip";
            app.ThemeButton = uibutton(bar, "Text", "Dark", "ButtonPushedFcn", @(~, ~) app.toggleTheme());
            app.ThemeButton.Layout.Column = 7;
            app.ThemeButton.UserData = "ghost";
        end

        function buildSafety(app, tab)
            lay = uigridlayout(tab, [1 3]);
            lay.ColumnWidth = {350, "1x", 340};
            lay.Padding = [12 12 12 12];
            lay.ColumnSpacing = 12;
            lay.UserData = "page";
            app.buildInputs(lay);
            app.buildMetrics(lay);
            app.buildEmission(lay);
        end

        function buildInputs(app, lay)
            form = uigridlayout(lay, [15 2]);
            form.Layout.Column = 1;
            form.ColumnWidth = {"1x", 140};
            form.RowHeight = [{24}, repmat({28}, 1, 12), {64}, {"1x"}];
            form.RowSpacing = 6;
            form.Padding = [12 12 12 12];
            form.UserData = "card";
            app.heading(form, "Protocol and calibration", 1);
            app.caption(form, "Transducer", 2);
            app.Probe = uidropdown(form, "Items", ["CTX-500  0.50 MHz", "CTX-250  0.25 MHz", "CTX-1000  1.00 MHz"], "ItemsData", [0.50, 0.25, 1.00]);
            app.Probe.Layout.Row = 2;
            app.Probe.Layout.Column = 2;
            app.Probe.UserData = "field";
            app.Probe.ValueChangedFcn = @(~, ~) app.onProbe();
            app.F0 = app.numRow(form, "f0 (MHz)", 0.50, 3, [0.01 10]);
            app.Drive = app.numRow(form, "Drive amplitude (Vpk)", 0, 4, [0 1000]);
            app.Sens = app.numRow(form, "Hydrophone sensitivity (kPa/V)", 0, 5, [0 1e5]);
            app.Prf = app.numRow(form, "PRF (Hz)", 10, 6, [0 1e5]);
            app.Pulse = app.numRow(form, "Pulse duration (ms)", 10, 7, [0 1e4]);
            app.DutyRead = app.readRow(form, "Duty cycle", 8);
            app.Duration = app.numRow(form, "Sonication duration (s)", 40, 9, [0 3600]);
            app.PulsesRead = app.readRow(form, "Pulses", 10);
            app.Margin = app.numRow(form, "Circuit margin (%)", 12, 11, [0 99]);
            app.caption(form, "Hydrophone ID", 12);
            app.Hydrophone = uieditfield(form, "text", "Placeholder", "e.g. HNR-0500");
            app.Hydrophone.Layout.Row = 12;
            app.Hydrophone.Layout.Column = 2;
            app.Hydrophone.UserData = "field";
            app.caption(form, "Calibration date", 13);
            app.CalDate = uieditfield(form, "text", "Placeholder", "YYYY-MM-DD");
            app.CalDate.Layout.Row = 13;
            app.CalDate.Layout.Column = 2;
            app.CalDate.UserData = "field";
            m = app.Limits.medium;
            note = uilabel(form, "Text", sprintf("Free-field %s, rho = %g kg/m3, c = %g m/s. Peak pressure = sensitivity x drive. No derating, no skull, no subject data.", m.name, m.rho_kg_m3, m.c_m_s), "WordWrap", "on");
            note.Layout.Row = 14;
            note.Layout.Column = [1 2];
            note.UserData = "muted";
        end

        function buildMetrics(app, lay)
            col = uigridlayout(lay, [4 1]);
            col.Layout.Column = 2;
            col.RowHeight = {24, 230, "1x", 76};
            col.RowSpacing = 12;
            col.Padding = [0 0 0 0];
            col.UserData = "page";
            app.heading(col, "FDA limits in water (Track 3, non-ophthalmic)", 1);
            tiles = uigridlayout(col, [1 3]);
            tiles.Layout.Row = 2;
            tiles.Padding = [0 0 0 0];
            tiles.ColumnSpacing = 12;
            tiles.UserData = "page";
            formulas = struct("mi", "MI = p / sqrt(f0)", "isppa", "ISPPA = p^2 / (2 rho c)", "ispta", "ISPTA = ISPPA x duty");
            app.Tiles = struct();
            keys = ["mi", "isppa", "ispta"];
            for index = 1:3
                key = keys(index);
                lim = app.Limits.limits.(key);
                tile = uigridlayout(tiles, [6 1]);
                tile.Layout.Column = index;
                tile.RowHeight = {22, 48, 20, 44, 20, 20};
                tile.RowSpacing = 2;
                tile.Padding = [12 10 12 10];
                tile.UserData = "card";
                app.heading(tile, lim.label, 1);
                value = uilabel(tile, "Text", "-", "FontSize", 34, "FontWeight", "bold");
                value.Layout.Row = 2;
                value.UserData = "skip";
                limitText = uilabel(tile, "Text", strtrim(sprintf("limit %g %s", lim.max, lim.unit)));
                limitText.Layout.Row = 3;
                limitText.UserData = "muted";
                gauge = uigauge(tile, "linear", "Limits", [0 150], "MajorTicks", 0:50:150, "MinorTicks", []);
                gauge.Layout.Row = 4;
                gauge.ScaleColors = [0.18 0.62 0.35; 0.90 0.66 0.15; 0.80 0.22 0.24];
                gauge.ScaleColorLimits = [0 80; 80 100; 100 150];
                gauge.UserData = "gauge";
                ratio = uilabel(tile, "Text", "% of limit");
                ratio.Layout.Row = 5;
                ratio.UserData = "text";
                formula = uilabel(tile, "Text", formulas.(key));
                formula.Layout.Row = 6;
                formula.UserData = "muted";
                app.Tiles.(key) = struct("value", value, "gauge", gauge, "ratio", ratio);
            end
            grid = uigridlayout(col, [7 4]);
            grid.Layout.Row = 3;
            grid.ColumnWidth = {"1.4x", "1x", "1x", "1.2x"};
            grid.RowHeight = {24, 24, 26, 26, 26, 30, 30};
            grid.Padding = [12 10 12 10];
            grid.UserData = "card";
            app.heading(grid, "Circuit thresholds", 1);
            heads = ["Ceiling", "Max pressure", "Max drive", ""];
            for index = 1:4
                lab = uilabel(grid, "Text", heads(index), "FontWeight", "bold");
                lab.Layout.Row = 2;
                lab.Layout.Column = index;
                lab.UserData = "muted";
            end
            app.Thresholds = struct();
            for index = 1:3
                key = keys(index);
                row = index + 2;
                name = uilabel(grid, "Text", app.Limits.limits.(key).label);
                name.Layout.Row = row;
                name.UserData = "text";
                p = uilabel(grid, "Text", "-");
                p.Layout.Row = row;
                p.Layout.Column = 2;
                p.UserData = "text";
                v = uilabel(grid, "Text", "-");
                v.Layout.Row = row;
                v.Layout.Column = 3;
                v.UserData = "text";
                tag = uilabel(grid, "Text", "");
                tag.Layout.Row = row;
                tag.Layout.Column = 4;
                tag.UserData = "skip";
                app.Thresholds.(key) = struct("name", name, "p", p, "v", v, "tag", tag);
            end
            app.Thresholds.limit = app.wideRow(grid, 6);
            app.Thresholds.drive = app.wideRow(grid, 7);
            app.Verdict = uilabel(col, "Text", "", "FontSize", 16, "FontWeight", "bold", "HorizontalAlignment", "center", "WordWrap", "on");
            app.Verdict.Layout.Row = 4;
            app.Verdict.UserData = "skip";
        end

        function buildEmission(app, lay)
            col = uigridlayout(lay, [12 2]);
            col.Layout.Column = 3;
            col.RowHeight = {24, 128, 40, 26, 64, 20, 40, 36, 40, 54, 34, "1x"};
            col.RowSpacing = 6;
            col.Padding = [12 12 12 12];
            col.UserData = "card";
            app.heading(col, "Emission", 1);
            lights = uigridlayout(col, [5 3]);
            lights.Layout.Row = 2;
            lights.Layout.Column = [1 2];
            lights.ColumnWidth = {18, "1x", 110};
            lights.RowHeight = repmat({20}, 1, 5);
            lights.RowSpacing = 4;
            lights.Padding = [0 0 0 0];
            lights.UserData = "card";
            keys = ["fda", "drive", "estop", "amp", "mbn"];
            texts = ["FDA limits (water)", "Drive under threshold", "Subject e-stop", "Amplifier", "MBN frequency (info)"];
            app.Lights = struct();
            for index = 1:5
                lamp = uilamp(lights);
                lamp.Layout.Row = index;
                name = uilabel(lights, "Text", texts(index));
                name.Layout.Row = index;
                name.Layout.Column = 2;
                name.UserData = "text";
                state = uilabel(lights, "Text", "", "HorizontalAlignment", "right");
                state.Layout.Row = index;
                state.Layout.Column = 3;
                state.UserData = "skip";
                app.Lights.(keys(index)) = struct("lamp", lamp, "state", state);
            end
            app.EstopButton = uibutton(col, "ButtonPushedFcn", @(~, ~) app.toggleEstop(), "FontWeight", "bold");
            app.EstopButton.Layout.Row = 3;
            app.EstopButton.Layout.Column = [1 2];
            app.EstopButton.UserData = "skip";
            app.FaultThermal = uicheckbox(col, "Text", "Amp thermal fault", "ValueChangedFcn", @(~, ~) app.onFault());
            app.FaultThermal.Layout.Row = 4;
            app.FaultThermal.UserData = "text";
            app.FaultOver = uicheckbox(col, "Text", "Amp overload", "ValueChangedFcn", @(~, ~) app.onFault());
            app.FaultOver.Layout.Row = 4;
            app.FaultOver.Layout.Column = 2;
            app.FaultOver.UserData = "text";
            app.Hero = uilabel(col, "Text", "Ready", "FontSize", 40, "FontWeight", "bold", "HorizontalAlignment", "center");
            app.Hero.Layout.Row = 5;
            app.Hero.Layout.Column = [1 2];
            app.Hero.UserData = "skip";
            app.ProgressRead = uilabel(col, "Text", "Simulated emission, no RF is sent to the amplifier.", "HorizontalAlignment", "center");
            app.ProgressRead.Layout.Row = 6;
            app.ProgressRead.Layout.Column = [1 2];
            app.ProgressRead.UserData = "muted";
            arm = uibutton(col, "Text", "Arm (3 s warning)", "ButtonPushedFcn", @(~, ~) app.arm());
            arm.Layout.Row = 7;
            arm.UserData = "primary";
            disarm = uibutton(col, "Text", "Disarm", "ButtonPushedFcn", @(~, ~) app.disarm(), "FontWeight", "bold");
            disarm.Layout.Row = 7;
            disarm.Layout.Column = 2;
            disarm.UserData = "danger";
            app.TestButton = uibutton(col, "Text", "Test tir (AD3 500 kHz)", "ButtonPushedFcn", @(~, ~) app.testTir());
            app.TestButton.Layout.Row = 8;
            app.TestButton.Layout.Column = [1 2];
            app.TestButton.UserData = "skip";
            app.TestRead = uilabel(col, "Text", "Wavegen 1 is off.", "WordWrap", "on");
            app.TestRead.Layout.Row = 9;
            app.TestRead.Layout.Column = [1 2];
            app.TestRead.UserData = "muted";
            app.MbnInfo = uilabel(col, "Text", "MBN: no results read. The safety check does not use them.", "WordWrap", "on");
            app.MbnInfo.Layout.Row = 10;
            app.MbnInfo.Layout.Column = [1 2];
            app.MbnInfo.UserData = "muted";
            export = uibutton(col, "Text", "Export JSON", "ButtonPushedFcn", @(~, ~) app.exportReport());
            export.Layout.Row = 11;
            export.UserData = "primary";
            folder = uibutton(col, "Text", "Open reports", "ButtonPushedFcn", @(~, ~) app.openReports());
            folder.Layout.Row = 11;
            folder.Layout.Column = 2;
            folder.UserData = "ghost";
            app.LogArea = uitextarea(col, "Editable", "off", "Value", {''}, "FontSize", 11);
            app.LogArea.Layout.Row = 12;
            app.LogArea.Layout.Column = [1 2];
            app.LogArea.UserData = "field";
        end

        function buildMbnTab(app, tab)
            lay = uigridlayout(tab, [2 1]);
            lay.RowHeight = {"1x", 40};
            lay.Padding = [10 8 10 8];
            lay.UserData = "page";
            app.MbnHost = uipanel(lay, "BorderType", "none");
            app.MbnHost.UserData = "mbn";
            bar = uigridlayout(lay, [1 3]);
            bar.Layout.Row = 2;
            bar.ColumnWidth = {220, 170, "1x"};
            bar.Padding = [0 4 0 4];
            bar.UserData = "page";
            app.TargetDrop = uidropdown(bar, "Items", "Left_Thalamus");
            app.TargetDrop.UserData = "field";
            read = uibutton(bar, "Text", "Read MBN results", "ButtonPushedFcn", @(~, ~) app.readMbn());
            read.Layout.Column = 2;
            read.UserData = "primary";
            app.MbnStatus = uilabel(bar, "Text", "Run the calculation above, then read the folder. Display only, the safety check stays in water.");
            app.MbnStatus.Layout.Column = 3;
            app.MbnStatus.UserData = "text";
        end

        function embedMbn(app)
            try
                cd(app.MbnRoot);
                app.Mbn = precalc_GUI(app.MbnHost);
                field = app.Mbn.SimulationfoldernamefullpathpreferredEditField;
                field.Value = fullfile(app.MbnRoot, "Simulation_test_001");
                changed = field.ValueChangedFcn;
                changed(field, []);
                app.TargetDrop.Items = cellstr(string(app.Mbn.alabels));
            catch err
                app.MbnStatus.Text = "precalc_GUI could not start: " + err.message;
            end
        end

        function readMbn(app)
            if isempty(app.Mbn) || ~isvalid(app.Mbn)
                return
            end
            info = mbn_summary(strtrim(app.Mbn.SimulationfoldernamefullpathpreferredEditField.Value), app.MbnRoot);
            app.State.mbn = tfus_operator.blankMbn();
            if ~info.ready
                app.MbnStatus.Text = "Missing in " + info.folder + ": " + strjoin(info.missing, ", ");
            else
                hit = find([info.targets.name] == string(app.TargetDrop.Value), 1);
                if isempty(hit)
                    app.MbnStatus.Text = "No map for " + app.TargetDrop.Value + " in this folder.";
                else
                    t = info.targets(hit);
                    app.State.mbn = struct("ready", true, "folder", info.folder, "target", t.name, "pose", t.pose, "freq_mhz", info.freq_mhz, "intensity", t.intensity);
                    app.MbnStatus.Text = sprintf("%s: pose %d at %.3f MHz, relative intensity %.3g (not a calibrated pressure).", t.name, t.pose, info.freq_mhz, t.intensity);
                    app.log("MBN read: " + app.MbnStatus.Text);
                end
            end
            app.recompute();
        end

        function onInput(app)
            if app.State.counting || app.State.firing
                app.cutoff("Protocol changed during emission");
            end
            app.recompute();
        end

        function onProbe(app)
            app.F0.Value = app.Probe.Value;
            app.onInput();
        end

        function onFault(app)
            app.log("Amplifier faults: thermal " + tfus_operator.onOff(app.FaultThermal.Value) + ", overload " + tfus_operator.onOff(app.FaultOver.Value) + ".");
            app.recompute();
        end

        function p = protocol(app)
            p = struct("f0_mhz", app.F0.Value, "drive_v", app.Drive.Value, "sensitivity_kpa_v", app.Sens.Value, ...
                "prf_hz", app.Prf.Value, "pulse_ms", app.Pulse.Value, "duration_s", app.Duration.Value, "margin_pct", app.Margin.Value);
        end

        function recompute(app)
            r = safety_eval(app.protocol(), app.Limits);
            app.Result = r;
            c = app.Colors;
            app.DutyRead.Text = sprintf("%.2f %%", r.duty * 100);
            app.PulsesRead.Text = sprintf("%d", r.pulses);
            calibrated = app.Sens.Value > 0;
            for key = ["mi", "isppa", "ispta"]
                tile = app.Tiles.(key);
                row = app.Thresholds.(key);
                if calibrated
                    tile.value.Text = tfus_operator.fmt(r.(key));
                    tile.value.FontColor = app.levelColor(r.ratio.(key));
                    tile.gauge.Value = min(100 * r.ratio.(key), 150);
                    tile.ratio.Text = sprintf("%.0f %% of the limit", 100 * r.ratio.(key));
                    row.v.Text = sprintf("%.2f V", r.vmax.(key));
                else
                    tile.value.Text = "-";
                    tile.value.FontColor = c.muted;
                    tile.gauge.Value = 0;
                    tile.ratio.Text = "Needs the hydrophone sensitivity";
                    row.v.Text = "-";
                end
                row.p.Text = tfus_operator.fmtP(r.pmax_mpa.(key));
                binding = calibrated && r.binding == key;
                row.tag.Text = tfus_operator.pick(binding, "binding", "");
                row.tag.FontColor = c.primary;
                weight = tfus_operator.pick(binding, "bold", "normal");
                row.name.FontWeight = weight;
                row.p.FontWeight = weight;
                row.v.FontWeight = weight;
            end
            if calibrated
                app.Thresholds.limit.Text = sprintf("Circuit threshold: %.2f V  (%.2f V x (1 - %g %%))", r.v_threshold, r.v_limit, app.Margin.Value);
                app.Thresholds.drive.Text = sprintf("Drive %.2f V  ->  peak pressure %.3f MPa in water", app.Drive.Value, r.pressure_mpa);
            else
                app.Thresholds.limit.Text = "Circuit threshold: enter the hydrophone sensitivity.";
                app.Thresholds.drive.Text = sprintf("Drive %.2f V", app.Drive.Value);
            end
            app.paintVerdict(r);
            app.paintLights(r);
            app.paintEmission();
        end

        function paintVerdict(app, r)
            if ~isempty(r.errors)
                app.Verdict.Text = "Incomplete: " + strjoin(r.errors, " ");
                app.Verdict.BackgroundColor = [0.62 0.45 0.10];
            elseif r.ok
                app.Verdict.Text = sprintf("Within FDA limits in water. Circuit threshold %.2f V.", r.v_threshold);
                app.Verdict.BackgroundColor = [0.12 0.45 0.28];
            else
                app.Verdict.Text = "Outside limits: " + strjoin(r.failures, " ");
                app.Verdict.BackgroundColor = [0.62 0.16 0.18];
            end
            app.Verdict.FontColor = [1 1 1];
        end

        function paintLights(app, r)
            ready = isempty(r.errors);
            limitsOk = ready && all([r.ratio.mi, r.ratio.isppa, r.ratio.ispta] <= 1);
            app.paintLight("fda", tfus_operator.pick(~ready, "idle", tfus_operator.pick(limitsOk, "ok", "bad")), tfus_operator.pick(~ready, "incomplete", tfus_operator.pick(limitsOk, "within", "exceeded")));
            driveOk = ready && app.Drive.Value <= r.v_threshold;
            app.paintLight("drive", tfus_operator.pick(~ready, "idle", tfus_operator.pick(driveOk, "ok", "bad")), tfus_operator.pick(~ready, "-", sprintf("%.2f / %.2f V", app.Drive.Value, r.v_threshold)));
            app.paintLight("estop", tfus_operator.pick(app.State.estop, "ok", "bad"), tfus_operator.pick(app.State.estop, "closed", "open"));
            ampOk = ~app.FaultThermal.Value && ~app.FaultOver.Value;
            app.paintLight("amp", tfus_operator.pick(ampOk, "ok", "bad"), tfus_operator.pick(ampOk, "ready", "fault"));
            m = app.State.mbn;
            if ~m.ready
                app.paintLight("mbn", "idle", "not read");
            elseif abs(m.freq_mhz - app.F0.Value) > 0.05
                app.paintLight("mbn", "warn", sprintf("MBN %.2f MHz", m.freq_mhz));
                app.MbnInfo.Text = sprintf("MBN: %s, pose %d, %.3f MHz differs from f0 %.3f MHz.", m.target, m.pose, m.freq_mhz, app.F0.Value);
            else
                app.paintLight("mbn", "ok", "match");
                app.MbnInfo.Text = sprintf("MBN: %s, pose %d, %.3f MHz.", m.target, m.pose, m.freq_mhz);
            end
            if ~m.ready
                app.MbnInfo.Text = "MBN: no results read. The safety check does not use them.";
            end
        end

        function paintLight(app, key, level, text)
            tones = struct("ok", app.okColor(), "bad", [0.85 0.25 0.27], "warn", [0.90 0.66 0.15], "idle", app.Colors.muted);
            row = app.Lights.(key);
            row.lamp.Color = tones.(level);
            row.state.Text = text;
            row.state.FontColor = tones.(level);
        end

        function paintEmission(app)
            phases = struct("STANDBY", app.Colors.pill, "ARMED", [0.90 0.66 0.15], "FIRING", [0.12 0.55 0.32], "DONE", app.Colors.primary, "CUT", [0.62 0.16 0.18]);
            app.PhaseLabel.Text = app.State.phase;
            app.PhaseLabel.BackgroundColor = phases.(app.State.phase);
            app.PhaseLabel.FontColor = tfus_operator.pick(app.State.phase == "STANDBY", app.Colors.muted, [1 1 1]);
            if app.State.estop
                app.EstopButton.Text = "Subject e-stop: CLOSED (click to open)";
                app.EstopButton.BackgroundColor = [0.12 0.45 0.28];
            else
                app.EstopButton.Text = "Subject e-stop: OPEN (click to close)";
                app.EstopButton.BackgroundColor = [0.62 0.16 0.18];
            end
            app.EstopButton.FontColor = [1 1 1];
            if app.TestOn
                app.TestButton.Text = "Stop test tir";
                app.TestButton.BackgroundColor = [0.62 0.16 0.18];
            else
                app.TestButton.Text = "Test tir (AD3 500 kHz)";
                app.TestButton.BackgroundColor = app.Colors.primary;
            end
            app.TestButton.FontColor = [1 1 1];
            if ~app.State.counting && ~app.State.firing
                app.Hero.FontColor = tfus_operator.pick(app.State.phase == "CUT", [0.85 0.25 0.27], app.Colors.text);
            end
        end

        function reason = armBlock(app)
            r = app.Result;
            reason = "";
            if ~isempty(r.errors)
                reason = r.errors(1);
            elseif ~r.ok
                reason = r.failures(1);
            elseif ~app.State.estop
                reason = "Subject e-stop is open.";
            elseif app.FaultThermal.Value || app.FaultOver.Value
                reason = "Amplifier reports a fault.";
            end
        end

        function arm(app)
            if app.State.counting || app.State.firing
                return
            end
            reason = app.armBlock();
            if reason ~= ""
                app.Hero.Text = "Refused";
                app.Hero.FontColor = [0.85 0.25 0.27];
                app.log("Arming refused: " + reason);
                return
            end
            app.State.counting = true;
            app.State.countT0 = datetime("now");
            app.State.phase = "ARMED";
            app.State.outcome = "";
            app.Hero.Text = "3";
            app.Hero.FontColor = [0.90 0.66 0.15];
            app.log(sprintf("Armed: %.2f V, threshold %.2f V, %g s.", app.Drive.Value, app.Result.v_threshold, app.Duration.Value));
            app.paintEmission();
        end

        function disarm(app)
            if app.State.counting || app.State.firing
                app.cutoff("Disarmed by the operator");
            else
                app.State.phase = "STANDBY";
                app.Hero.Text = "Ready";
                app.ProgressRead.Text = "Simulated emission, no RF is sent to the amplifier.";
                app.paintEmission();
            end
        end

        function cutoff(app, why)
            app.State.counting = false;
            app.State.firing = false;
            app.State.phase = "CUT";
            app.State.outcome = "Cut: " + why;
            app.Hero.Text = "Cut";
            app.Hero.FontColor = [0.85 0.25 0.27];
            app.ProgressRead.Text = why;
            app.log("Emission cut: " + why);
            app.paintEmission();
        end

        function onTick(app)
            if isempty(app.UIFigure) || ~isvalid(app.UIFigure) || ~(app.State.counting || app.State.firing)
                return
            end
            reason = app.armBlock();
            if reason ~= ""
                app.cutoff(reason);
                return
            end
            if app.State.counting
                left = 3 - seconds(datetime("now") - app.State.countT0);
                if left > 0
                    app.Hero.Text = sprintf("%d", ceil(left));
                    return
                end
                app.State.counting = false;
                app.State.firing = true;
                app.State.fireT0 = datetime("now");
                app.State.phase = "FIRING";
                app.Hero.Text = "RF";
                app.Hero.FontColor = [0.18 0.75 0.45];
                app.log("Emission started (simulated).");
                app.paintEmission();
                return
            end
            elapsed = seconds(datetime("now") - app.State.fireT0);
            total = app.Duration.Value;
            if elapsed >= total
                app.State.firing = false;
                app.State.phase = "DONE";
                app.State.outcome = "Completed within limits";
                app.Hero.Text = "Done";
                app.ProgressRead.Text = sprintf("%g s delivered, %d pulses.", total, app.Result.pulses);
                app.log("Emission completed: " + app.ProgressRead.Text);
                app.paintEmission();
            else
                app.ProgressRead.Text = sprintf("%.1f / %g s  (simulated)", elapsed, total);
            end
        end

        function toggleEstop(app)
            app.State.estop = ~app.State.estop;
            app.log("Subject e-stop " + tfus_operator.pick(app.State.estop, "closed.", "opened."));
            if ~app.State.estop && app.TestOn
                app.TestRead.Text = ad3_sine("stop");
                app.TestOn = false;
            end
            app.recompute();
            if ~app.State.estop && (app.State.counting || app.State.firing)
                app.cutoff("E-stop opened");
            end
        end

        function testTir(app)
            if app.TestOn
                app.TestRead.Text = ad3_sine("stop");
                app.TestOn = false;
            else
                app.TestRead.Text = "Opening Analog Discovery 3...";
                drawnow;
                [message, ok] = ad3_sine("start");
                app.TestOn = ok;
                app.TestRead.Text = message;
            end
            app.log("Test tir: " + app.TestRead.Text);
            app.paintEmission();
        end

        function exportReport(app)
            out = fullfile(app.GuiRoot, "reports");
            if ~isfolder(out)
                mkdir(out);
            end
            stamp = string(datetime("now"), "yyyyMMdd_HHmmss");
            file = fullfile(out, "session_" + stamp + ".json");
            r = app.Result;
            payload = struct( ...
                "app", "matlab", "time", string(datetime("now"), "yyyy-MM-dd'T'HH:mm:ss"), ...
                "subject", app.Subject.Value, "operator", app.Operator.Value, ...
                "phase", app.State.phase, "outcome", app.State.outcome, ...
                "limits", app.Limits, "protocol", app.protocol(), ...
                "calibration", struct("hydrophone", app.Hydrophone.Value, "date", app.CalDate.Value, "transducer", app.Probe.Items{app.Probe.ItemsData == app.Probe.Value}), ...
                "result", rmfield(r, ["errors", "failures"]), "errors", {cellstr(r.errors)}, "failures", {cellstr(r.failures)}, ...
                "mbn", app.State.mbn, "log", {app.LogArea.Value});
            fid = fopen(file, "w");
            fwrite(fid, jsonencode(payload, "PrettyPrint", true), "char");
            fclose(fid);
            app.log("Exported " + file);
        end

        function openReports(app)
            out = fullfile(app.GuiRoot, "reports");
            if ~isfolder(out)
                mkdir(out);
            end
            winopen(out);
        end

        function log(app, text)
            line = string(datetime("now"), "HH:mm:ss") + "  " + text;
            lines = string(app.LogArea.Value(:));
            lines = lines(strlength(lines) > 0);
            app.LogArea.Value = cellstr([line; lines(1:min(end, 199))]);
        end

        function toggleTheme(app)
            app.applyTheme(tfus_operator.pick(app.ThemeName == "light", "dark", "light"));
        end

        function applyTheme(app, name)
            app.ThemeName = name;
            app.Colors = tfus_operator.palette(name);
            app.ThemeButton.Text = tfus_operator.pick(name == "light", "Dark", "Light");
            if isprop(app.UIFigure, "Theme")
                app.UIFigure.Theme = name;
            end
            app.UIFigure.Color = app.Colors.page;
            app.restyleNode(app.UIFigure);
            if ~isempty(app.MbnHost) && isvalid(app.MbnHost)
                app.paintMbnNode(app.MbnHost);
            end
            app.recompute();
        end

        function restyleNode(app, node)
            if ~isgraphics(node)
                return
            end
            c = app.Colors;
            role = "";
            if isprop(node, "UserData") && (ischar(node.UserData) || isstring(node.UserData))
                role = string(node.UserData);
            end
            switch role
                case {"skip", "mbn"}
                    return
                case {"page", "card"}
                    tone = tfus_operator.pick(role == "page", c.page, c.card);
                    if isprop(node, "BackgroundColor")
                        node.BackgroundColor = tone;
                    end
                    if isa(node, "matlab.ui.container.Tab")
                        node.ForegroundColor = c.text;
                    end
                case "mark"
                    node.BackgroundColor = c.primary;
                    node.FontColor = [1 1 1];
                case {"title", "text"}
                    node.FontColor = c.text;
                case "muted"
                    node.FontColor = c.muted;
                case "primary"
                    node.BackgroundColor = c.primary;
                    node.FontColor = [1 1 1];
                case "danger"
                    node.BackgroundColor = [0.62 0.16 0.18];
                    node.FontColor = [1 1 1];
                case "ghost"
                    node.BackgroundColor = c.card;
                    node.FontColor = c.text;
                case "field"
                    node.BackgroundColor = c.field;
                    node.FontColor = c.text;
                case "gauge"
                    node.BackgroundColor = c.card;
                    node.FontColor = c.muted;
            end
            if ~isprop(node, "Children")
                return
            end
            children = node.Children;
            for index = 1:numel(children)
                app.restyleNode(children(index));
            end
        end

        function paintMbnNode(app, node)
            if ~isgraphics(node)
                return
            end
            c = app.Colors;
            if isa(node, "matlab.ui.container.GridLayout")
                node.BackgroundColor = app.mbnSurface(node);
            elseif isequal(node, app.MbnHost)
                node.BackgroundColor = c.page;
            elseif isa(node, "matlab.ui.container.Panel") || isa(node, "matlab.ui.container.ButtonGroup")
                node.BackgroundColor = c.card;
                node.ForegroundColor = c.text;
            elseif isa(node, "matlab.ui.control.Label") || isa(node, "matlab.ui.control.CheckBox") || isa(node, "matlab.ui.control.RadioButton")
                node.FontColor = c.text;
            elseif isa(node, "matlab.ui.control.Button")
                node.BackgroundColor = c.primary;
                node.FontColor = [1 1 1];
            elseif isa(node, "matlab.ui.control.EditField") || isa(node, "matlab.ui.control.NumericEditField") || isa(node, "matlab.ui.control.DropDown")
                node.BackgroundColor = c.field;
                node.FontColor = c.text;
            elseif isa(node, "matlab.ui.control.UIAxes")
                node.Color = c.card;
                node.XColor = c.muted;
                node.YColor = c.muted;
                node.ZColor = c.muted;
            end
            if ~isprop(node, "Children")
                return
            end
            children = node.Children;
            for index = 1:numel(children)
                app.paintMbnNode(children(index));
            end
        end

        function tone = mbnSurface(app, node)
            parent = node.Parent;
            while isgraphics(parent) && ~isequal(parent, app.MbnHost)
                if isa(parent, "matlab.ui.container.Panel") || isa(parent, "matlab.ui.container.ButtonGroup")
                    tone = app.Colors.card;
                    return
                end
                parent = parent.Parent;
            end
            tone = app.Colors.page;
        end

        function color = okColor(app)
            color = tfus_operator.pick(app.ThemeName == "light", [0.08 0.50 0.30], [0.31 0.81 0.54]);
        end

        function color = levelColor(app, ratio)
            if ratio > 1
                color = [0.85 0.25 0.27];
            elseif ratio > 0.8
                color = [0.85 0.58 0.10];
            else
                color = app.okColor();
            end
        end

        function heading(~, parent, text, row)
            lab = uilabel(parent, "Text", text, "FontWeight", "bold", "FontSize", 14);
            lab.Layout.Row = row;
            span = numel(parent.ColumnWidth);
            if span > 1
                lab.Layout.Column = [1 span];
            end
            lab.UserData = "title";
        end

        function caption(~, parent, text, row)
            lab = uilabel(parent, "Text", text);
            lab.Layout.Row = row;
            lab.UserData = "text";
        end

        function field = numRow(app, parent, text, value, row, limits)
            app.caption(parent, text, row);
            field = uieditfield(parent, "numeric", "Value", value, "Limits", limits);
            field.Layout.Row = row;
            field.Layout.Column = 2;
            field.UserData = "field";
            field.ValueChangedFcn = @(~, ~) app.onInput();
        end

        function lab = readRow(app, parent, text, row)
            app.caption(parent, text, row);
            lab = uilabel(parent, "Text", "-", "FontWeight", "bold", "HorizontalAlignment", "right");
            lab.Layout.Row = row;
            lab.Layout.Column = 2;
            lab.UserData = "text";
        end

        function lab = wideRow(~, parent, row)
            lab = uilabel(parent, "Text", "-", "FontWeight", "bold");
            lab.Layout.Row = row;
            lab.Layout.Column = [1 4];
            lab.UserData = "text";
        end
    end

    methods (Static, Access = private)
        function colors = palette(name)
            if name == "light"
                colors = struct("page", [0.86 0.89 0.92], "card", [0.97 0.98 0.99], "text", [0.07 0.09 0.13], ...
                    "muted", [0.33 0.38 0.45], "primary", [0.10 0.31 0.61], "field", [1 1 1], "pill", [0.78 0.81 0.85]);
            else
                colors = struct("page", [0.055 0.075 0.106], "card", [0.090 0.118 0.169], "text", [0.906 0.929 0.973], ...
                    "muted", [0.576 0.627 0.722], "primary", [0.122 0.435 0.922], "field", [0.055 0.078 0.118], "pill", [0.133 0.157 0.220]);
            end
        end

        function state = blankState()
            state = struct("estop", false, "counting", false, "firing", false, "phase", "STANDBY", "outcome", "", ...
                "countT0", datetime("now"), "fireT0", datetime("now"), "mbn", tfus_operator.blankMbn());
        end

        function m = blankMbn()
            m = struct("ready", false, "folder", "", "target", "", "pose", 0, "freq_mhz", 0, "intensity", 0);
        end

        function out = pick(flag, yes, no)
            if flag
                out = yes;
            else
                out = no;
            end
        end

        function text = fmt(value)
            if value >= 100
                text = sprintf("%.0f", value);
            elseif value >= 10
                text = sprintf("%.1f", value);
            else
                text = sprintf("%.2f", value);
            end
        end

        function text = fmtP(value)
            if isfinite(value)
                text = sprintf("%.3f MPa", value);
            else
                text = "no limit";
            end
        end

        function text = onOff(flag)
            text = tfus_operator.pick(flag, "on", "off");
        end
    end
end
