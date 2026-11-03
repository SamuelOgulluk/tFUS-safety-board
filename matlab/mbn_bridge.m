function mbn_bridge(statusFile, stopFile)
% Runs precalc_GUI for the Python interface and mirrors its results to a JSON file.
    here = fileparts(mfilename("fullpath"));
    root = fullfile(fileparts(here), "vendor", "tFUS_neuronavigation");
    addpath(here);
    addpath(root);
    cd(root);
    app = precalc_GUI();
    app.UIFigure.Name = "tFUS MBN bridge";
    field = app.SimulationfoldernamefullpathpreferredEditField;
    field.Value = fullfile(root, "Simulation_test_001");
    changed = field.ValueChangedFcn;
    changed(field, []);
    last = "";
    while isvalid(app) && isvalid(app.UIFigure) && ~isfile(stopFile)
        info = mbn_summary(strtrim(field.Value), root);
        info.alive = true;
        info.labels = string(app.alabels);
        text = jsonencode(info);
        if text ~= last
            write_atomic(statusFile, text);
            last = text;
        end
        pause(1);
    end
    write_atomic(statusFile, jsonencode(struct("alive", false)));
    if isvalid(app)
        delete(app);
    end
end

function write_atomic(file, text)
    temp = file + ".tmp";
    fid = fopen(temp, "w");
    fwrite(fid, text, "char");
    fclose(fid);
    movefile(temp, file, "f");
end
