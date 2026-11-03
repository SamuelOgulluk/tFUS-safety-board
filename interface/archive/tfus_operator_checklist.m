classdef tfus_operator < matlab.apps.AppBase
    % Chaine operateur tFUS, portee depuis l'interface Python, avec precalc_GUI dans l'etape MBN.

    properties (Access = public)
        UIFigure matlab.ui.Figure
        Mbn matlab.apps.AppBase
    end

    properties (Access = private)
        GuiRoot
        MbnRoot
        Clock
        Page = 1
        Pages
        RailButtons
        Pills
        Lights
        Subject
        Operator
        HomeCount
        HomeNext
        HomeDetail
        HomeGo
        Card
        MbnHost
        MbnHint
        MbnLock
        MbnStatus
        TargetDrop
        F0
        Prf
        Pulse
        Duration
        Pressure
        Margin
        CalW
        CalArea
        CalK
        CalInstrument
        CalCertificate
        CalDate
        DutyLabel
        ProtocolBanner
        MetricLabel
        DacPlan
        DacRead
        ProbeBox
        GelSlider
        GelLabel
        GelRead
        HwBanner
        DistSlider
        AngSlider
        LockState
        LockRead
        Hero
        FaultThermal
        FaultOver
        TestButton
        TestRead
        TestOn = false
        ReportTitle
        ReportBody
        EstopButton
        State
        ThemeName = "light"
        Colors
        ThemeButton
        HeaderBar
        Rail
        Side
        InfoButton
        HomeCard
    end

    methods (Access = public)
        function app = tfus_operator
            app.GuiRoot = fileparts(fileparts(mfilename("fullpath")));
            app.MbnRoot = fullfile(app.GuiRoot, "vendor", "tFUS_neuronavigation");
            addpath(fileparts(mfilename("fullpath")));
            addpath(app.MbnRoot);
            cd(app.MbnRoot);
            app.State = app.blankState();
            app.createShell();
            app.embedMbn();
            app.applyTheme("light");
            app.Clock = timer("ExecutionMode", "fixedSpacing", "Period", 0.2, "TimerFcn", @(~, ~) app.onTick());
            start(app.Clock);
            registerApp(app, app.UIFigure);
            app.UIFigure.Visible = "on";
            drawnow;
            app.showPage(1);
            app.refresh();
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
            app.UIFigure.Name = "Neuronavigation tFUS";
            app.UIFigure.Color = [0.07 0.09 0.13];
            app.UIFigure.CloseRequestFcn = @(~, ~) delete(app);
            root = uigridlayout(app.UIFigure, [2 1]);
            root.RowHeight = {54, "1x"};
            root.ColumnWidth = {"1x"};
            root.Padding = [0 0 0 0];
            root.RowSpacing = 0;
            app.buildHeader(root);
            body = uigridlayout(root, [1 3]);
            body.Layout.Row = 2;
            body.ColumnWidth = {228, "1x", 320};
            body.Padding = [0 0 0 0];
            body.ColumnSpacing = 0;
            app.buildRail(body);
            app.Card = uipanel(body, "BorderType", "none", "AutoResizeChildren", "off");
            app.Card.UserData = "page";
            app.Card.Layout.Column = 2;
            app.Card.SizeChangedFcn = @(src, ~) app.fitPages(src);
            app.Pages = gobjects(1, 7);
            for index = 1:7
                app.Pages(index) = uipanel(app.Card, "Units", "pixels", "Position", [1 1 800 700], "BorderType", "none", "Visible", "off");
                app.Pages(index).UserData = "page";
            end
            app.buildHome();
            app.buildMbnPage();
            app.buildProtocol();
            app.buildHardware();
            app.buildLock();
            app.buildShot();
            app.buildReport();
            app.buildSide(body);
        end

        function buildHeader(app, root)
            bar = uigridlayout(root, [1 7]);
            bar.Layout.Row = 1;
            bar.ColumnWidth = {64, 168, 130, 130, "1x", 88, 40};
            bar.BackgroundColor = [0.07 0.09 0.13];
            bar.Padding = [12 8 12 8];
            bar.UserData = "page";
            app.HeaderBar = bar;
            mark = uilabel(bar, "Text", "tFUS", "FontWeight", "bold", "FontColor", [1 1 1], "HorizontalAlignment", "center", "BackgroundColor", [0.102 0.310 0.612]);
            mark.Layout.Column = 1;
            mark.UserData = "mark";
            title = uilabel(bar, "Text", "Neuronavigation", "FontSize", 18, "FontWeight", "bold", "FontColor", [0.07 0.09 0.13]);
            title.Layout.Column = 2;
            title.UserData = "title";
            app.Subject = uieditfield(bar, "text", "Value", "S-001", "Placeholder", "Subject ID");
            app.Subject.Layout.Column = 3;
            app.Subject.UserData = "field";
            app.Subject.ValueChangedFcn = @(~, ~) app.refresh();
            app.Operator = uieditfield(bar, "text", "Placeholder", "Operator");
            app.Operator.Layout.Column = 4;
            app.Operator.UserData = "field";
            app.Operator.ValueChangedFcn = @(~, ~) app.refresh();
            pills = uigridlayout(bar, [1 4]);
            pills.Layout.Column = 5;
            pills.ColumnWidth = {"1x", "1x", "1x", "1x"};
            pills.Padding = [0 0 0 0];
            pills.UserData = "page";
            names = ["STANDBY", "ARMED", "FIRING", "POST-CHECK"];
            keys = ["STANDBY", "ARMED", "FIRING", "POSTCHECK"];
            app.Pills = struct();
            for index = 1:numel(names)
                lab = uilabel(pills, "Text", names(index), "HorizontalAlignment", "center", "FontSize", 11, "FontColor", [0.55 0.60 0.68], "BackgroundColor", [0.12 0.14 0.18]);
                lab.Layout.Column = index;
                app.Pills.(keys(index)) = lab;
            end
            app.ThemeButton = uibutton(bar, "Text", "Dark", "ButtonPushedFcn", @(~, ~) app.toggleTheme());
            app.ThemeButton.Layout.Column = 6;
            app.ThemeButton.UserData = "ghost";
            app.InfoButton = uibutton(bar, "Text", "i", "ButtonPushedFcn", @(~, ~) app.showHelp());
            app.InfoButton.Layout.Column = 7;
            app.InfoButton.UserData = "ghost";
        end

        function buildRail(app, body)
            rail = uigridlayout(body, [8 1]);
            rail.Layout.Column = 1;
            rail.UserData = "rail";
            app.Rail = rail;
            rail.RowHeight = {52, 52, 52, 52, 52, 52, 52, "1x"};
            rail.BackgroundColor = [0.06 0.07 0.10];
            rail.Padding = [8 8 8 8];
            rail.RowSpacing = 6;
            labels = {
                "H   Home" + newline + "Where you are"
                "1   MBN" + newline + "Segmentation and ceilings"
                "2   Protocol" + newline + "Waveform and checks"
                "3   Hardware" + newline + "Limits and skin gel"
                "4   Target lock" + newline + "Pose and e-stop"
                "5   Shot" + newline + "Arming and emission"
                "6   Close-out" + newline + "Report and traces"
            };
            app.RailButtons = gobjects(1, 7);
            for index = 1:7
                btn = uibutton(rail, "Text", labels{index}, "ButtonPushedFcn", @(~, ~) app.showPage(index));
                btn.Layout.Row = index;
                btn.HorizontalAlignment = "left";
                btn.FontSize = 12;
                btn.UserData = "step";
                app.RailButtons(index) = btn;
            end
        end

        function buildSide(app, body)
            side = uigridlayout(body, [12 3]);
            side.Layout.Column = 3;
            side.ColumnWidth = {22, "1x", 78};
            side.RowHeight = {24, 26, 26, 26, 26, 26, 26, 26, 26, 26, 64, "1x"};
            side.Padding = [12 12 12 12];
            side.RowSpacing = 4;
            side.UserData = "side";
            app.Side = side;
            title = uilabel(side, "Text", "Interlocks", "FontWeight", "bold");
            title.Layout.Row = 1;
            title.Layout.Column = [1 3];
            title.UserData = "title";
            keys = ["mbn", "proto", "probe", "dac", "vswr", "cool", "lock", "estop", "tomco"];
            texts = ["MBN", "Protocol", "Probe", "Board limits", "Gel on the skin", "Cooldown", "Target lock", "E-stop", "Tomco"];
            app.Lights = struct();
            for index = 1:numel(keys)
                lamp = uilamp(side, "Color", [0.45 0.50 0.56]);
                lamp.Layout.Row = index + 1;
                lamp.Layout.Column = 1;
                lab = uilabel(side, "Text", texts(index));
                lab.Layout.Row = index + 1;
                lab.Layout.Column = 2;
                lab.UserData = "text";
                state = uilabel(side, "Text", "waiting", "HorizontalAlignment", "right");
                state.Layout.Row = index + 1;
                state.Layout.Column = 3;
                state.UserData = "muted";
                app.Lights.(keys(index)) = struct("lamp", lamp, "name", lab, "state", state);
            end
            app.EstopButton = uibutton(side, "Text", "Subject e-stop: open", "ButtonPushedFcn", @(~, ~) app.toggleEstop());
            app.EstopButton.Layout.Row = 11;
            app.EstopButton.Layout.Column = [1 3];
            app.EstopButton.BackgroundColor = [0.55 0.16 0.18];
            app.EstopButton.FontColor = [1 1 1];
        end

        function buildHome(app)
            lay = uigridlayout(app.Pages(1), [1 3]);
            lay.ColumnWidth = {"1x", 640, "1x"};
            lay.Padding = [24 16 24 16];
            lay.UserData = "page";
            col = uigridlayout(lay, [5 1]);
            col.Layout.Column = 2;
            col.RowHeight = {32, 36, 24, 124, "1x"};
            col.RowSpacing = 8;
            col.UserData = "page";
            app.styledTitle(col, "Operator guide", 1);
            sub = uilabel(col, "Text", "One chain, in order. The card below is the only next action. The list under it is the rest of the session.");
            sub.Layout.Row = 2;
            sub.WordWrap = "on";
            sub.UserData = "muted";
            app.HomeCount = uilabel(col, "Text", "0 of 6 complete", "FontWeight", "bold");
            app.HomeCount.Layout.Row = 3;
            app.HomeCount.UserData = "title";
            card = uigridlayout(col, [3 2]);
            card.Layout.Row = 4;
            card.RowHeight = {24, 32, 36};
            card.ColumnWidth = {200, "1x"};
            card.Padding = [12 10 12 10];
            card.UserData = "card";
            app.HomeCard = card;
            app.HomeNext = uilabel(card, "Text", "Compute MBN ceilings", "FontWeight", "bold");
            app.HomeNext.Layout.Column = [1 2];
            app.HomeNext.UserData = "title";
            app.HomeDetail = uilabel(card, "Text", "");
            app.HomeDetail.Layout.Row = 2;
            app.HomeDetail.Layout.Column = [1 2];
            app.HomeDetail.UserData = "muted";
            app.HomeGo = uibutton(card, "Text", "Open MBN", "ButtonPushedFcn", @(~, ~) app.openNext());
            app.HomeGo.Layout.Row = 3;
            app.HomeGo.Layout.Column = 1;
            app.HomeGo.UserData = "primary";
            steps = uigridlayout(col, [6 1]);
            steps.Layout.Row = 5;
            steps.RowHeight = repmat({44}, 1, 6);
            steps.Scrollable = "on";
            steps.Padding = [0 0 0 0];
            steps.UserData = "page";
            titles = ["MBN", "Protocol", "Hardware", "Target lock", "Shot", "Close-out"];
            details = ["Segmentation and ceilings", "Waveform and checks", "Limits and skin gel", "Pose and e-stop", "Arming and emission", "Report and traces"];
            for index = 1:6
                btn = uibutton(steps, "Text", titles(index) + "  —  " + details(index), "ButtonPushedFcn", @(~, ~) app.showPage(index + 1));
                btn.Layout.Row = index;
                btn.HorizontalAlignment = "left";
                btn.UserData = "ghost";
            end
        end

        function buildMbnPage(app)
            lay = uigridlayout(app.Pages(2), [2 1]);
            lay.RowHeight = {"1x", 72};
            lay.Padding = [10 8 10 8];
            lay.RowSpacing = 8;
            lay.UserData = "page";
            app.MbnHost = uipanel(lay, "BorderType", "none");
            app.MbnHost.Layout.Row = 1;
            app.MbnHost.UserData = "skip";
            bar = uigridlayout(lay, [2 3]);
            bar.Layout.Row = 2;
            bar.RowHeight = {22, 32};
            bar.ColumnWidth = {240, 170, "1x"};
            bar.Padding = [0 0 0 0];
            bar.UserData = "page";
            app.MbnHint = uilabel(bar, "Text", "Target used when locking the mSOUND folder");
            app.MbnHint.Layout.Column = [1 3];
            app.MbnHint.UserData = "muted";
            app.TargetDrop = uidropdown(bar, "Items", "Left_Thalamus");
            app.TargetDrop.Layout.Row = 2;
            app.TargetDrop.UserData = "field";
            app.MbnLock = uibutton(bar, "Text", "Lock MBN results", "ButtonPushedFcn", @(~, ~) app.lockMbn());
            app.MbnLock.Layout.Row = 2;
            app.MbnLock.Layout.Column = 2;
            app.MbnLock.UserData = "primary";
            app.MbnStatus = uilabel(bar, "Text", "Run the calculation above, then lock this folder.");
            app.MbnStatus.Layout.Row = 2;
            app.MbnStatus.Layout.Column = 3;
            app.MbnStatus.UserData = "text";
        end

        function buildProtocol(app)
            lay = uigridlayout(app.Pages(3), [1 2]);
            lay.ColumnWidth = {460, "1x"};
            lay.Padding = [16 12 16 12];
            lay.UserData = "page";
            form = uigridlayout(lay, [16 1]);
            form.RowHeight = repmat({28}, 1, 16);
            form.Padding = [10 10 10 10];
            form.UserData = "card";
            intro = uilabel(form, "Text", "The waveform is defined here. A rejected protocol cannot write the limits.");
            intro.WordWrap = "on";
            intro.UserData = "muted";
            app.F0 = app.numField(form, "f0 (MHz)", 0.50, 2);
            app.Prf = app.numField(form, "PRF (Hz)", 10, 3);
            app.Pulse = app.numField(form, "Pulse duration (ms)", 10, 4);
            app.DutyLabel = uilabel(form, "Text", "Duty cycle: 10 %");
            app.DutyLabel.Layout.Row = 5;
            app.DutyLabel.UserData = "text";
            app.Duration = app.numField(form, "Total duration (s)", 40, 6);
            app.Pressure = app.numField(form, "Target pressure (MPa)", 0.40, 7);
            app.Margin = app.numField(form, "Threshold margin (%)", 12, 8);
            app.CalW = app.numField(form, "Measured W0 (mW)", 0, 9);
            app.CalArea = app.numField(form, "Beam area -12 dB (cm2)", 0, 10);
            app.CalK = app.numField(form, "In-situ sensitivity (kPa/V)", 0, 11);
            app.CalInstrument = uieditfield(form, "text", "Placeholder", "Hydrophone and instrument IDs");
            app.CalInstrument.Layout.Row = 12;
            app.CalInstrument.UserData = "field";
            app.CalCertificate = uieditfield(form, "text", "Placeholder", "Calibration certificate");
            app.CalCertificate.Layout.Row = 13;
            app.CalCertificate.UserData = "field";
            app.CalDate = uieditfield(form, "text", "Placeholder", "Calibration date YYYY-MM-DD");
            app.CalDate.Layout.Row = 14;
            app.CalDate.UserData = "field";
            check = uibutton(form, "Text", "Check protocol", "ButtonPushedFcn", @(~, ~) app.checkProtocol());
            check.Layout.Row = 16;
            check.UserData = "primary";
            right = uigridlayout(lay, [3 1]);
            right.Layout.Column = 2;
            right.RowHeight = {70, "1x", 28};
            right.UserData = "page";
            app.ProtocolBanner = uilabel(right, "Text", "Waiting for locked MBN results, then for the check.");
            app.ProtocolBanner.WordWrap = "on";
            app.ProtocolBanner.UserData = "text";
            app.MetricLabel = uilabel(right, "Text", "MI, ISPPA and ISPTA appear after the check.");
            app.MetricLabel.UserData = "text";
            app.MetricLabel.Layout.Row = 2;
            app.MetricLabel.VerticalAlignment = "top";
            for field = [app.F0, app.Prf, app.Pulse, app.Duration, app.Pressure, app.Margin, app.CalW, app.CalArea, app.CalK]
                field.ValueChangedFcn = @(~, ~) app.invalidateProtocol();
            end
        end

        function buildHardware(app)
            lay = uigridlayout(app.Pages(4), [3 1]);
            lay.RowHeight = {"1x", 36, 48};
            lay.Padding = [16 12 16 12];
            lay.UserData = "page";
            cols = uigridlayout(lay, [1 2]);
            cols.ColumnWidth = {"1x", "1x"};
            cols.UserData = "page";
            left = uigridlayout(cols, [4 1]);
            left.UserData = "card";
            left.RowHeight = {24, "1x", 36, 36};
            app.cardTitle(left, "1   Limits on the board", 1);
            app.DacPlan = uilabel(left, "Text", "No accepted protocol yet.");
            app.DacPlan.Layout.Row = 2;
            app.DacPlan.WordWrap = "on";
            app.DacPlan.UserData = "text";
            app.DacRead = uilabel(left, "Text", "Board reading: not checked yet.");
            app.DacRead.UserData = "muted";
            app.DacRead.Layout.Row = 3;
            write = uibutton(left, "Text", "Write the limits and read them back", "ButtonPushedFcn", @(~, ~) app.writeDac());
            write.Layout.Row = 4;
            write.UserData = "primary";
            right = uigridlayout(cols, [7 1]);
            right.Layout.Column = 2;
            right.UserData = "card";
            right.RowHeight = {24, 22, 28, 22, 28, 28, 32};
            app.cardTitle(right, "2   Gel between transducer and scalp", 1);
            app.label(right, "Transducer", 2);
            app.ProbeBox = uidropdown(right, "Items", ["CTX-500-F60  0.50 MHz", "CTX-250-F80  0.25 MHz", "CTX-1000-F50  1.00 MHz"], "ItemsData", [0.50, 0.25, 1.00]);
            app.ProbeBox.Layout.Row = 3;
            app.ProbeBox.UserData = "field";
            app.ProbeBox.ValueChangedFcn = @(~, ~) app.onProbe();
            app.GelLabel = uilabel(right, "Text", "Gel on the skin: 94%");
            app.GelLabel.UserData = "text";
            app.GelLabel.Layout.Row = 4;
            app.GelSlider = uislider(right, "Limits", [0 100], "Value", 94);
            app.GelSlider.Layout.Row = 5;
            app.GelSlider.ValueChangedFcn = @(~, ~) app.onGel();
            app.GelRead = uilabel(right, "Text", "Echo: not measured yet.");
            app.GelRead.UserData = "muted";
            app.GelRead.Layout.Row = 6;
            ping = uibutton(right, "Text", "Send the weak tone", "ButtonPushedFcn", @(~, ~) app.pingGel());
            ping.Layout.Row = 7;
            ping.UserData = "primary";
            app.HwBanner = uilabel(lay, "Text", "Next: write the limits, then send the weak tone.");
            app.HwBanner.UserData = "text";
            app.HwBanner.Layout.Row = 2;
            faults = uigridlayout(lay, [1 2]);
            faults.Layout.Row = 3;
            bad = uibutton(faults, "Text", "Disturb the reading", "ButtonPushedFcn", @(~, ~) app.disturbDac());
            bad.UserData = "ghost";
            good = uibutton(faults, "Text", "Clear that fault", "ButtonPushedFcn", @(~, ~) app.clearDacFault());
            good.UserData = "ghost";
            good.Layout.Column = 2;
        end

        function buildLock(app)
            lay = uigridlayout(app.Pages(5), [6 1]);
            lay.RowHeight = {44, 28, 36, 36, 36, 36};
            lay.Padding = [16 12 16 12];
            lay.UserData = "page";
            intro = uilabel(lay, "Text", "Distance must stay under 2 mm and angle under 3° of the MBN pose for 2.5 s, with the subject e-stop closed.");
            intro.UserData = "muted";
            intro.WordWrap = "on";
            app.LockRead = uilabel(lay, "Text", "No MBN reference pose yet.", "FontWeight", "bold");
            app.LockRead.Layout.Row = 2;
            app.LockRead.UserData = "title";
            dist = uigridlayout(lay, [1 2]);
            dist.Layout.Row = 3;
            dist.ColumnWidth = {150, "1x"};
            dist.Padding = [0 0 0 0];
            dist.UserData = "page";
            distLab = uilabel(dist, "Text", "Distance error (mm)");
            distLab.UserData = "text";
            app.DistSlider = uislider(dist, "Limits", [0 20], "Value", 8);
            app.DistSlider.Layout.Column = 2;
            app.DistSlider.ValueChangedFcn = @(~, ~) app.onPose();
            ang = uigridlayout(lay, [1 2]);
            ang.Layout.Row = 4;
            ang.ColumnWidth = {150, "1x"};
            ang.Padding = [0 0 0 0];
            ang.UserData = "page";
            angLab = uilabel(ang, "Text", "Angle error (°)");
            angLab.UserData = "text";
            app.AngSlider = uislider(ang, "Limits", [0 20], "Value", 6);
            app.AngSlider.Layout.Column = 2;
            app.AngSlider.ValueChangedFcn = @(~, ~) app.onPose();
            row = uigridlayout(lay, [1 2]);
            row.Layout.Row = 5;
            row.Padding = [0 0 0 0];
            approach = uibutton(row, "Text", "Approach the target", "ButtonPushedFcn", @(~, ~) app.approach());
            approach.UserData = "primary";
            drift = uibutton(row, "Text", "Simulate a movement", "ButtonPushedFcn", @(~, ~) app.drift());
            drift.Layout.Column = 2;
            drift.UserData = "ghost";
            app.LockState = uilabel(lay, "Text", "Lock not acquired", "FontSize", 18, "FontWeight", "bold");
            app.LockState.UserData = "title";
            app.LockState.Layout.Row = 6;
        end

        function buildShot(app)
            lay = uigridlayout(app.Pages(6), [5 1]);
            lay.RowHeight = {36, 72, 32, 40, 48};
            lay.Padding = [16 12 16 12];
            lay.UserData = "page";
            intro = uilabel(lay, "Text", "Test tir sends a 500 kHz sine from the open WaveForms window, so the scope stays on screen. Arm still only runs the countdown.");
            intro.UserData = "muted";
            intro.WordWrap = "on";
            app.Hero = uilabel(lay, "Text", "Ready", "FontSize", 36, "FontWeight", "bold", "HorizontalAlignment", "center");
            app.Hero.UserData = "title";
            app.Hero.Layout.Row = 2;
            faults = uigridlayout(lay, [1 2]);
            faults.Layout.Row = 3;
            faults.Padding = [0 0 0 0];
            app.FaultThermal = uicheckbox(faults, "Text", "Amplifier thermal fault");
            app.FaultThermal.UserData = "text";
            app.FaultThermal.ValueChangedFcn = @(~, ~) app.refresh();
            app.FaultOver = uicheckbox(faults, "Text", "Amplifier overload");
            app.FaultOver.UserData = "text";
            app.FaultOver.Layout.Column = 2;
            app.FaultOver.ValueChangedFcn = @(~, ~) app.refresh();
            tone = uigridlayout(lay, [1 2]);
            tone.Layout.Row = 4;
            tone.ColumnWidth = {220, "1x"};
            tone.Padding = [0 0 0 0];
            app.TestButton = uibutton(tone, "Text", "Test tir", "ButtonPushedFcn", @(~, ~) app.testTir());
            app.TestButton.UserData = "primary";
            app.TestRead = uilabel(tone, "Text", "WaveForms scope stays open. Wavegen 1 is off.", "WordWrap", "on");
            app.TestRead.UserData = "muted";
            app.TestRead.Layout.Column = 2;
            row = uigridlayout(lay, [1 2]);
            row.Layout.Row = 5;
            row.Padding = [0 0 0 0];
            arm = uibutton(row, "Text", "Arm — 3 s warning", "ButtonPushedFcn", @(~, ~) app.arm());
            arm.UserData = "primary";
            disarm = uibutton(row, "Text", "Disarm", "ButtonPushedFcn", @(~, ~) app.disarm());
            disarm.Layout.Column = 2;
            disarm.BackgroundColor = [0.55 0.16 0.18];
            disarm.FontColor = [1 1 1];
        end

        function buildReport(app)
            lay = uigridlayout(app.Pages(7), [4 1]);
            lay.RowHeight = {36, "1x", 40, 28};
            lay.Padding = [16 12 16 12];
            lay.UserData = "page";
            app.ReportTitle = uilabel(lay, "Text", "No shot archived", "FontSize", 18, "FontWeight", "bold");
            app.ReportTitle.UserData = "title";
            app.ReportBody = uilabel(lay, "Text", "The report appears after a shot or a cutoff.");
            app.ReportBody.UserData = "muted";
            app.ReportBody.Layout.Row = 2;
            app.ReportBody.VerticalAlignment = "top";
            row = uigridlayout(lay, [1 2]);
            row.Layout.Row = 3;
            row.ColumnWidth = {180, 140};
            row.Padding = [0 0 0 0];
            export = uibutton(row, "Text", "Export JSON", "ButtonPushedFcn", @(~, ~) app.exportReport());
            export.UserData = "primary";
            folder = uibutton(row, "Text", "Open folder", "ButtonPushedFcn", @(~, ~) app.openReports());
            folder.UserData = "ghost";
            folder.Layout.Column = 2;
        end

        function embedMbn(app)
            app.Mbn = precalc_GUI(app.MbnHost);
            folder = fullfile(app.MbnRoot, "Simulation_test_001");
            app.Mbn.SimulationfoldernamefullpathpreferredEditField.Value = folder;
            changed = app.Mbn.SimulationfoldernamefullpathpreferredEditField.ValueChangedFcn;
            changed(app.Mbn.SimulationfoldernamefullpathpreferredEditField, []);
            app.TargetDrop.Items = cellstr(string(app.Mbn.alabels));
        end

        function toggleTheme(app)
            if app.ThemeName == "light"
                app.applyTheme("dark");
            else
                app.applyTheme("light");
            end
        end

        function applyTheme(app, name)
            app.ThemeName = name;
            app.Colors = tfus_operator.palette(name);
            if name == "light"
                app.ThemeButton.Text = "Dark";
            else
                app.ThemeButton.Text = "Light";
            end
            app.UIFigure.Color = app.Colors.page;
            app.restyleNode(app.UIFigure);
            app.styleMbn();
            app.refresh();
        end

        function styleMbn(app)
            if isempty(app.MbnHost) || ~isvalid(app.MbnHost)
                return
            end
            app.paintMbnNode(app.MbnHost);
        end

        function paintMbnNode(app, node)
            if ~isgraphics(node)
                return
            end
            colors = app.Colors;
            if isa(node, "matlab.ui.container.GridLayout")
                node.BackgroundColor = app.mbnSurface(node, colors);
            elseif isequal(node, app.MbnHost)
                node.BackgroundColor = colors.page;
            elseif isa(node, "matlab.ui.container.Panel") || isa(node, "matlab.ui.container.ButtonGroup")
                node.BackgroundColor = colors.card;
                if isprop(node, "ForegroundColor")
                    node.ForegroundColor = colors.text;
                end
            elseif isa(node, "matlab.ui.control.Label")
                node.FontColor = colors.text;
            elseif isa(node, "matlab.ui.control.Button")
                node.BackgroundColor = colors.primary;
                node.FontColor = [1 1 1];
            elseif isa(node, "matlab.ui.control.EditField") || isa(node, "matlab.ui.control.NumericEditField") || isa(node, "matlab.ui.control.DropDown")
                node.BackgroundColor = colors.field;
                node.FontColor = colors.text;
            elseif isa(node, "matlab.ui.control.CheckBox") || isa(node, "matlab.ui.control.RadioButton")
                node.FontColor = colors.text;
            elseif isa(node, "matlab.ui.control.UIAxes")
                node.Color = colors.card;
                node.XColor = colors.muted;
                node.YColor = colors.muted;
                node.ZColor = colors.muted;
            end
            if ~isprop(node, "Children")
                return
            end
            children = node.Children;
            for index = 1:numel(children)
                app.paintMbnNode(children(index));
            end
        end

        function tone = mbnSurface(app, node, colors)
            parent = node.Parent;
            while isgraphics(parent) && ~isequal(parent, app.MbnHost)
                if isa(parent, "matlab.ui.container.Panel") || isa(parent, "matlab.ui.container.ButtonGroup")
                    tone = colors.card;
                    return
                end
                parent = parent.Parent;
            end
            tone = colors.page;
        end

        function restyleNode(app, node)
            if ~isgraphics(node) || isequal(node, app.MbnHost)
                return
            end
            c = app.Colors;
            role = "";
            if isprop(node, "UserData") && (ischar(node.UserData) || isstring(node.UserData))
                role = string(node.UserData);
            end
            switch role
                case "skip"
                    return
                case {"page", "rail", "side", "card"}
                    if role == "page"
                        tone = c.page;
                    elseif role == "rail"
                        tone = c.rail;
                    elseif role == "side"
                        tone = c.side;
                    else
                        tone = c.card;
                    end
                    if isprop(node, "BackgroundColor")
                        node.BackgroundColor = tone;
                    end
                case "note"
                    if isprop(node, "BackgroundColor")
                        node.BackgroundColor = c.noteBg;
                    end
                    if isprop(node, "FontColor")
                        node.FontColor = c.noteFg;
                    end
                case "mark"
                    node.BackgroundColor = c.primary;
                    node.FontColor = [1 1 1];
                case {"title", "text"}
                    if isprop(node, "FontColor")
                        node.FontColor = c.text;
                    end
                case "muted"
                    if isprop(node, "FontColor")
                        node.FontColor = c.muted;
                    end
                case "primary"
                    node.BackgroundColor = c.primary;
                    node.FontColor = [1 1 1];
                case "ghost"
                    node.BackgroundColor = c.card;
                    node.FontColor = c.text;
                case "field"
                    if isprop(node, "BackgroundColor")
                        node.BackgroundColor = c.field;
                    end
                    if isprop(node, "FontColor")
                        node.FontColor = c.text;
                    end
                otherwise
                    if isa(node, "matlab.ui.control.Label") && isprop(node, "FontColor")
                        node.FontColor = c.text;
                    elseif isa(node, "matlab.ui.control.CheckBox")
                        node.FontColor = c.text;
                    end
            end
            if ~isprop(node, "Children")
                return
            end
            children = node.Children;
            for index = 1:numel(children)
                app.restyleNode(children(index));
            end
        end

        function showPage(app, index)
            app.Page = index;
            for k = 1:numel(app.Pages)
                app.Pages(k).Visible = tfus_operator.onOff(k == index);
            end
            app.fitPages(app.Card);
            app.paintRail();
        end

        function fitPages(app, src)
            if nargin < 2 || isempty(src) || ~isvalid(src)
                return
            end
            if isempty(app.Pages)
                return
            end
            box = getpixelposition(src);
            width = max(box(3), 1);
            height = max(box(4), 1);
            for k = 1:numel(app.Pages)
                page = app.Pages(k);
                if ~isgraphics(page)
                    continue
                end
                page.Units = "pixels";
                page.Position = [1 1 width height];
            end
        end

        function openNext(app)
            flags = app.stageDone();
            next = find(~flags, 1, "first");
            if isempty(next)
                app.showPage(7);
            else
                app.showPage(next + 1);
            end
        end

        function lockMbn(app)
            folder = strtrim(app.Mbn.SimulationfoldernamefullpathpreferredEditField.Value);
            if ~isfolder(folder)
                folder = fullfile(app.MbnRoot, folder);
            end
            names = ["app_data.mat", "mSOUND_inputs.mat", "SOL_Beams.mat", "SOL_ScalpMaps.mat"];
            missing = names(~isfile(fullfile(folder, names)));
            if ~isempty(missing)
                app.State.mbn = false;
                app.MbnStatus.Text = "Missing: " + strjoin(missing, ", ");
                app.invalidateAfterMbn();
                app.refresh();
                return
            end
            maps = load(fullfile(folder, "SOL_ScalpMaps.mat"), "alabels", "scalpMaps_faces");
            beams = load(fullfile(folder, "SOL_Beams.mat"), "I_max");
            inputs = load(fullfile(folder, "mSOUND_inputs.mat"), "FREQ", "CENTER_mv");
            labels = app.asLabels(maps.alabels);
            target = string(app.TargetDrop.Value);
            hit = find(string(labels) == target, 1, "first");
            if isempty(hit)
                app.MbnStatus.Text = "The locked folder has no map for " + target + ".";
                app.State.mbn = false;
                app.refresh();
                return
            end
            faces = double(maps.scalpMaps_faces);
            centers = double(inputs.CENTER_mv);
            if size(faces, 1) ~= size(centers, 1) && size(faces, 2) == size(centers, 1)
                faces = faces.';
            end
            column = faces(:, hit);
            column(~isfinite(column)) = -inf;
            [intensity, pose] = max(column);
            app.State.mbn = true;
            app.State.folder = folder;
            app.State.target = target;
            app.State.pose = pose;
            app.State.fMHz = app.freqMhz(inputs.FREQ);
            app.State.intensity = intensity;
            app.State.center = centers(pose, :);
            app.F0.Value = app.State.fMHz;
            app.invalidateAfterMbn();
            app.State.mbn = true;
            app.MbnStatus.Text = sprintf("Locked pose %d for %s at %.3f MHz. Relative intensity %.3g, not a calibrated pressure.", pose, target, app.State.fMHz, intensity);
            app.refresh();
        end

        function checkProtocol(app)
            app.State.protocol = false;
            reasons = {};
            if ~app.State.mbn
                reasons{end + 1} = "Lock the mSOUND folder on the MBN step first."; %#ok<AGROW>
            elseif abs(app.F0.Value - app.State.fMHz) > 0.05
                reasons{end + 1} = sprintf("f0 must stay on the MBN frequency %.3f MHz.", app.State.fMHz); %#ok<AGROW>
            end
            if app.CalW.Value <= 0 || app.CalArea.Value <= 0 || app.CalK.Value <= 0
                reasons{end + 1} = "W0, beam area and in-situ sensitivity are required."; %#ok<AGROW>
            end
            if strlength(strtrim(app.CalInstrument.Value)) == 0 || strlength(strtrim(app.CalCertificate.Value)) == 0 || strlength(strtrim(app.CalDate.Value)) == 0
                reasons{end + 1} = "Instrument, certificate and calibration date are required."; %#ok<AGROW>
            end
            duty = app.duty();
            pressurePa = app.Pressure.Value * 1e6;
            mi = (pressurePa / 1e6) / sqrt(max(app.F0.Value, 1e-9));
            isppa = (pressurePa ^ 2) / (2 * 1000 * 1540) / 10000;
            ispta = isppa * min(max(duty, 0), 1);
            if mi > 1.9
                reasons{end + 1} = sprintf("MI %.2f exceeds 1.90.", mi); %#ok<AGROW>
            end
            if isppa > 190
                reasons{end + 1} = sprintf("ISPPA %.1f W/cm2 exceeds 190.", isppa); %#ok<AGROW>
            end
            if ispta > 0.720
                reasons{end + 1} = sprintf("ISPTA %.3f W/cm2 exceeds 0.720.", ispta); %#ok<AGROW>
            end
            voltage = (app.Pressure.Value * 1000) / max(app.CalK.Value, 1e-9);
            power = app.CalW.Value * (1 + app.Margin.Value / 100);
            app.MetricLabel.Text = sprintf("Duty %.1f %%\nMI %.2f / 1.90\nISPPA %.2f / 190 W/cm2\nISPTA %.3f / 0.720 W/cm2\nVreq %.2f V\nBoard power limit %.1f mW", duty * 100, mi, isppa, ispta, voltage, power);
            if isempty(reasons)
                app.State.protocol = true;
                app.State.voltage = voltage;
                app.State.power = power;
                app.ProtocolBanner.Text = sprintf("Protocol accepted. Thresholds ready: %.2f V and %.1f mW.", voltage, power);
            else
                app.State.dac = false;
                app.State.gel = false;
                app.ProtocolBanner.Text = strjoin(string(reasons), " ");
            end
            app.refresh();
        end

        function invalidateProtocol(app)
            app.State.protocol = false;
            app.State.dac = false;
            app.State.gel = false;
            app.State.locked = false;
            app.DutyLabel.Text = sprintf("Duty cycle: %.1f %%", app.duty() * 100);
            app.ProtocolBanner.Text = "Inputs changed. Check the protocol again.";
            app.refresh();
        end

        function writeDac(app)
            if ~app.State.protocol
                app.DacPlan.Text = "No accepted protocol yet.";
                app.DacRead.Text = "Write refused.";
                app.State.dac = false;
            elseif app.State.dacFault
                app.DacPlan.Text = sprintf("Command %.2f V and %.1f mW.", app.State.voltage, app.State.power);
                app.DacRead.Text = "Board reading disagrees with the command.";
                app.State.dac = false;
            else
                app.DacPlan.Text = sprintf("Command %.2f V and %.1f mW.", app.State.voltage, app.State.power);
                app.DacRead.Text = "Board reading matches the command.";
                app.State.dac = true;
            end
            app.refresh();
        end

        function disturbDac(app)
            app.State.dacFault = true;
            app.State.dac = false;
            app.DacRead.Text = "A bad board reading is armed. Write the limits again.";
            app.refresh();
        end

        function clearDacFault(app)
            app.State.dacFault = false;
            app.DacRead.Text = "Fault cleared. Write the limits again.";
            app.refresh();
        end

        function pingGel(app)
            gel = app.GelSlider.Value;
            app.GelLabel.Text = sprintf("Gel on the skin: %.0f%%", gel);
            if ~app.probeMatches()
                app.State.gel = false;
                app.GelRead.Text = "The connector transducer is not the MBN frequency.";
            elseif gel < 80
                app.State.gel = false;
                app.GelRead.Text = sprintf("Echo %.1f. Air in the gel blocks the shot.", 3.4);
            else
                app.State.gel = true;
                app.GelRead.Text = "Echo 1.3. The gel layer is continuous.";
            end
            app.refresh();
        end

        function onGel(app)
            app.State.gel = false;
            app.GelLabel.Text = sprintf("Gel on the skin: %.0f%%", app.GelSlider.Value);
            app.GelRead.Text = "Gel changed. Send the weak tone again.";
            app.refresh();
        end

        function onProbe(app)
            app.State.gel = false;
            app.GelRead.Text = "Transducer changed. Send the weak tone again.";
            app.refresh();
        end

        function onPose(app)
            app.State.locked = false;
            app.State.hold = 0;
            app.refresh();
        end

        function approach(app)
            app.DistSlider.Value = 0.4;
            app.AngSlider.Value = 0.4;
            app.onPose();
        end

        function drift(app)
            app.DistSlider.Value = 8;
            app.AngSlider.Value = 6;
            app.onPose();
        end

        function toggleEstop(app)
            app.State.estop = ~app.State.estop;
            if ~app.State.estop
                app.State.locked = false;
                app.State.hold = 0;
                if app.TestOn
                    app.TestRead.Text = ad3_sine("stop");
                    app.TestOn = false;
                end
                if app.State.counting || app.State.firing
                    app.cutoff("E-stop opened");
                end
            end
            app.refresh();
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
            app.refresh();
        end

        function arm(app)
            reason = app.armBlock();
            if reason ~= ""
                app.Hero.Text = "Refused";
                app.Hero.FontColor = [1 0.45 0.48];
                app.ReportBody.Text = reason;
                return
            end
            app.State.counting = true;
            app.State.firing = false;
            app.State.countT0 = datetime("now");
            app.Hero.Text = "3";
            app.Hero.FontColor = [0.95 0.86 0.55];
            app.refresh();
        end

        function disarm(app)
            if app.State.counting || app.State.firing
                app.cutoff("Disarmed before the end of the shot");
            else
                app.State.counting = false;
                app.State.firing = false;
                app.Hero.Text = "Ready";
                app.Hero.FontColor = [0.93 0.95 0.98];
            end
            app.refresh();
        end

        function onTick(app)
            if isempty(app.UIFigure) || ~isvalid(app.UIFigure)
                return
            end
            changed = false;
            inBox = app.DistSlider.Value <= 2 && app.AngSlider.Value <= 3 && app.State.estop && app.State.mbn;
            if inBox && ~app.State.locked
                app.State.hold = app.State.hold + 0.2;
                if app.State.hold >= 2.5
                    app.State.locked = true;
                end
                changed = true;
            elseif ~inBox && (app.State.hold > 0 || app.State.locked)
                app.State.hold = 0;
                app.State.locked = false;
                if app.State.counting || app.State.firing
                    app.cutoff("Pose left the MBN box");
                end
                changed = true;
            end
            if app.State.counting
                left = 3 - seconds(datetime("now") - app.State.countT0);
                if left > 0
                    app.Hero.Text = sprintf("%.0f", ceil(left));
                else
                    app.State.counting = false;
                    if app.FaultThermal.Value || app.FaultOver.Value || app.armBlock() ~= ""
                        app.cutoff("Unblank refused");
                    else
                        app.State.firing = true;
                        app.State.fireT0 = datetime("now");
                        app.Hero.Text = "RF";
                        app.Hero.FontColor = [0.18 0.81 0.54];
                    end
                end
                changed = true;
            elseif app.State.firing && seconds(datetime("now") - app.State.fireT0) >= 1.2
                app.State.firing = false;
                app.State.fired = true;
                app.State.outcome = "Within limits";
                app.Hero.Text = "Done";
                app.ReportTitle.Text = "Within limits";
                app.ReportBody.Text = app.reportText();
                changed = true;
            end
            if changed
                app.refresh();
            end
        end

        function exportReport(app)
            if ~app.State.fired && app.State.outcome == ""
                app.ReportBody.Text = "Nothing to export yet.";
                return
            end
            out = fullfile(app.GuiRoot, "reports");
            if ~isfolder(out)
                mkdir(out);
            end
            stamp = string(datetime("now"), "yyyyMMdd_HHmmss");
            file = fullfile(out, "session_" + stamp + ".json");
            payload = struct( ...
                "subject", app.Subject.Value, ...
                "operator", app.Operator.Value, ...
                "outcome", app.State.outcome, ...
                "target", app.State.target, ...
                "folder", app.State.folder, ...
                "f_mhz", app.State.fMHz, ...
                "voltage_v", app.State.voltage, ...
                "power_mw", app.State.power);
            fid = fopen(file, "w");
            fwrite(fid, jsonencode(payload, "PrettyPrint", true));
            fclose(fid);
            app.State.exported = true;
            app.ReportBody.Text = "Exported " + file;
            app.refresh();
        end

        function openReports(app)
            out = fullfile(app.GuiRoot, "reports");
            if ~isfolder(out)
                mkdir(out);
            end
            winopen(out);
        end

        function showHelp(app)
            texts = [
                "Home shows the next action. The chain is ordered."
                "MBN is precalc_GUI: load the mask, porosity and aseg, mesh the scalp, choose the transducer, run mSOUND, then lock the folder."
                "Protocol blocks the shot when f0 leaves the MBN frequency or MI, ISPPA or ISPTA cross their ceilings."
                "Hardware writes the voltage and power limits, then checks the gel with a weak tone."
                "Target lock holds the MBN pose under 2 mm and 3° for 2.5 s with the e-stop closed."
                "Arm starts a 3 s countdown. Disarm, e-stop or motion sends no RF."
                "Close-out writes the session JSON after a shot or a cutoff."
            ];
            uialert(app.UIFigure, texts(app.Page), "This screen", "Icon", "info");
        end

        function refresh(app)
            flags = app.stageDone();
            app.HomeCount.Text = sprintf("%d of 6 complete", nnz(flags));
            next = find(~flags, 1, "first");
            prompts = {
                "Compute MBN ceilings", "Run precalc_GUI, then lock the simulation folder.", "Open MBN"
                "Check the waveform", "f0 stays on the MBN frequency. Calibration is required.", "Open Protocol"
                "Load the board and the gel", "Write the limits, then send the weak tone.", "Open Hardware"
                "Hold the target lock", "Stay under 2 mm and 3° for 2.5 s with the e-stop closed.", "Open Target lock"
                "Arm the shot", "The countdown does not drive an amplifier.", "Open Shot"
                "Export the session", "Write the JSON trace for this shot.", "Open Close-out"
            };
            if isempty(next)
                app.HomeNext.Text = "Session closed";
                app.HomeDetail.Text = "The chain is complete for this shot.";
                app.HomeGo.Text = "Open Close-out";
            else
                app.HomeNext.Text = prompts{next, 1};
                app.HomeDetail.Text = prompts{next, 2};
                app.HomeGo.Text = prompts{next, 3};
            end
            if app.State.mbn
                app.LockRead.Text = sprintf("MBN pose %d, %s, %.3f MHz.", app.State.pose, app.State.target, app.State.fMHz);
            end
            held = app.State.locked;
            if held
                app.LockState.Text = "Target lock held";
                app.LockState.FontColor = app.okColor();
            else
                app.LockState.Text = sprintf("Lock not acquired (%.1f / 2.5 s)", app.State.hold);
                app.LockState.FontColor = app.Colors.text;
            end
            if app.State.protocol
                app.DacPlan.Text = sprintf("Ready to write %.2f V and %.1f mW.", app.State.voltage, app.State.power);
            end
            if app.State.dac && app.State.gel
                app.HwBanner.Text = "Limits and gel are accepted.";
            end
            app.paintLight("mbn", app.State.mbn, "locked", "waiting");
            app.paintLight("proto", app.State.protocol, "accepted", "waiting");
            app.paintLight("probe", app.probeMatches(), "match", "waiting");
            app.paintLight("dac", app.State.dac, "confirmed", "waiting");
            app.paintLight("vswr", app.State.gel, "coupled", "waiting");
            app.paintLight("cool", true, "ready", "waiting");
            app.paintLight("lock", app.State.locked, "held", "waiting");
            app.paintLight("estop", app.State.estop, "closed", "open");
            tomcoOk = ~app.FaultThermal.Value && ~app.FaultOver.Value;
            app.paintLight("tomco", tomcoOk, "ready", "fault");
            if app.TestOn
                app.TestButton.Text = "Stop test tir";
                app.TestButton.BackgroundColor = [0.55 0.16 0.18];
                app.TestButton.FontColor = [1 1 1];
            else
                app.TestButton.Text = "Test tir";
                app.TestButton.BackgroundColor = app.Colors.primary;
                app.TestButton.FontColor = [1 1 1];
            end
            if app.State.estop
                app.EstopButton.Text = "Subject e-stop: closed";
                app.EstopButton.BackgroundColor = [0.12 0.45 0.28];
            else
                app.EstopButton.Text = "Subject e-stop: open";
                app.EstopButton.BackgroundColor = [0.55 0.16 0.18];
            end
            app.paintPhase();
            app.paintRail();
        end

        function color = okColor(app)
            if app.ThemeName == "light"
                color = [0.08 0.45 0.28];
            else
                color = [0.31 0.81 0.54];
            end
        end

        function paintRail(app)
            c = app.Colors;
            for index = 1:numel(app.RailButtons)
                if index == app.Page
                    app.RailButtons(index).BackgroundColor = c.primary;
                    app.RailButtons(index).FontColor = [1 1 1];
                else
                    app.RailButtons(index).BackgroundColor = c.rail;
                    app.RailButtons(index).FontColor = c.text;
                end
            end
        end

        function paintPhase(app)
            phase = "STANDBY";
            if app.State.fired
                phase = "POSTCHECK";
            elseif app.State.firing
                phase = "FIRING";
            elseif app.State.counting
                phase = "ARMED";
            end
            names = ["STANDBY", "ARMED", "FIRING", "POSTCHECK"];
            labels = ["STANDBY", "ARMED", "FIRING", "POST-CHECK"];
            for index = 1:numel(names)
                lab = app.Pills.(names(index));
                lab.Text = labels(index);
                if names(index) == phase
                    lab.BackgroundColor = app.Colors.primary;
                    lab.FontColor = [1 1 1];
                else
                    lab.BackgroundColor = app.Colors.pill;
                    lab.FontColor = app.Colors.muted;
                end
            end
        end

        function paintLight(app, key, ok, yesText, noText)
            row = app.Lights.(key);
            if ok
                row.lamp.Color = app.okColor();
                row.state.Text = yesText;
                row.state.FontColor = app.okColor();
            else
                row.lamp.Color = app.Colors.muted;
                row.state.Text = noText;
                row.state.FontColor = app.Colors.muted;
            end
            row.name.FontColor = app.Colors.text;
        end

        function flags = stageDone(app)
            flags = [
                app.State.mbn
                app.State.protocol
                app.State.dac && app.State.gel
                app.State.locked
                app.State.fired
                app.State.exported
            ];
        end

        function reason = armBlock(app)
            reason = "";
            if ~app.State.protocol
                reason = "Arming refused: the protocol is not accepted.";
            elseif ~app.State.dac
                reason = "Arming refused: the board limits are not confirmed.";
            elseif ~app.State.gel || ~app.probeMatches()
                reason = "Arming refused: gel or transducer does not match.";
            elseif ~app.State.locked || ~app.State.estop
                reason = "Arming refused: hold the MBN pose with the e-stop closed.";
            elseif app.FaultThermal.Value || app.FaultOver.Value
                reason = "Arming refused: Tomco reports a fault.";
            end
        end

        function cutoff(app, why)
            app.State.counting = false;
            app.State.firing = false;
            app.State.fired = true;
            app.State.outcome = why;
            app.Hero.Text = "Cut";
            app.Hero.FontColor = [1 0.45 0.48];
            app.ReportTitle.Text = why;
            app.ReportBody.Text = app.reportText();
        end

        function text = reportText(app)
            text = sprintf("%s\nSubject %s\nTarget %s\nPose %d\n%.2f V, %.1f mW", app.State.outcome, app.Subject.Value, app.State.target, app.State.pose, app.State.voltage, app.State.power);
        end

        function ok = probeMatches(app)
            if ~app.State.mbn
                ok = false;
                return
            end
            ok = abs(app.ProbeBox.Value - app.State.fMHz) <= 0.05;
        end

        function value = duty(app)
            value = app.Prf.Value * (app.Pulse.Value / 1000);
        end

        function invalidateAfterMbn(app)
            app.State.protocol = false;
            app.State.dac = false;
            app.State.gel = false;
            app.State.locked = false;
            app.State.hold = 0;
            app.State.fired = false;
            app.State.exported = false;
            app.State.counting = false;
            app.State.firing = false;
            app.State.outcome = "";
        end

        function styledTitle(app, parent, text, row)
            lab = uilabel(parent, "Text", text, "FontSize", 18, "FontWeight", "bold");
            lab.Layout.Row = row;
            lab.UserData = "title";
        end

        function cardTitle(app, parent, text, row)
            lab = uilabel(parent, "Text", text, "FontWeight", "bold");
            lab.Layout.Row = row;
            lab.UserData = "title";
        end

        function label(app, parent, text, row)
            lab = uilabel(parent, "Text", text);
            lab.Layout.Row = row;
            lab.UserData = "muted";
        end

        function field = numField(app, parent, caption, value, row)
            rowLay = uigridlayout(parent, [1 2]);
            rowLay.Layout.Row = row;
            rowLay.ColumnWidth = {"1x", 100};
            rowLay.Padding = [0 0 0 0];
            rowLay.UserData = "card";
            captionLabel = uilabel(rowLay, "Text", caption);
            captionLabel.UserData = "text";
            field = uieditfield(rowLay, "numeric", "Value", value);
            field.UserData = "field";
            field.Layout.Column = 2;
        end
    end

    methods (Static, Access = private)
        function colors = palette(name)
            if name == "light"
                colors = struct( ...
                    "page", [0.718 0.761 0.812], ...
                    "card", [0.933 0.945 0.957], ...
                    "rail", [0.659 0.706 0.761], ...
                    "side", [0.659 0.706 0.761], ...
                    "text", [0.071 0.094 0.125], ...
                    "muted", [0.173 0.220 0.282], ...
                    "noteBg", [0.918 0.843 0.643], ...
                    "noteFg", [0.239 0.173 0.031], ...
                    "primary", [0.102 0.310 0.612], ...
                    "field", [0.969 0.973 0.980], ...
                    "pill", [0.773 0.808 0.847]);
            else
                colors = struct( ...
                    "page", [0.055 0.075 0.106], ...
                    "card", [0.090 0.118 0.169], ...
                    "rail", [0.071 0.094 0.133], ...
                    "side", [0.078 0.106 0.153], ...
                    "text", [0.906 0.929 0.973], ...
                    "muted", [0.576 0.627 0.722], ...
                    "noteBg", [0.165 0.141 0.086], ...
                    "noteFg", [0.941 0.843 0.635], ...
                    "primary", [0.122 0.435 0.922], ...
                    "field", [0.055 0.078 0.118], ...
                    "pill", [0.133 0.157 0.220]);
            end
        end

        function state = blankState()
            state = struct( ...
                "mbn", false, "folder", "", "target", "", "pose", 0, "fMHz", 0, "intensity", 0, "center", [0 0 0], ...
                "protocol", false, "voltage", 0, "power", 0, "dac", false, "dacFault", false, "gel", false, ...
                "locked", false, "hold", 0, "estop", false, "counting", false, "firing", false, ...
                "countT0", datetime("now"), "fireT0", datetime("now"), "fired", false, "exported", false, "outcome", "");
        end

        function labels = asLabels(raw)
            if iscell(raw)
                labels = cellfun(@(item) char(string(item)), raw, "UniformOutput", false);
            else
                labels = cellstr(string(raw));
            end
        end

        function mhz = freqMhz(raw)
            value = double(raw(1));
            if value > 10000
                mhz = value / 1e6;
            elseif value > 20
                mhz = value / 1e3;
            else
                mhz = value;
            end
        end

        function flag = onOff(on)
            if on
                flag = "on";
            else
                flag = "off";
            end
        end
    end
end
