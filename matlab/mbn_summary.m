function info = mbn_summary(folder, mbnRoot)
% Best pose per target from an mSOUND folder, for display only.
    if nargin > 1 && ~isfolder(folder)
        folder = fullfile(mbnRoot, folder);
    end
    names = ["app_data.mat", "mSOUND_inputs.mat", "SOL_Beams.mat", "SOL_ScalpMaps.mat"];
    info = struct("folder", string(folder), "ready", false, "missing", strings(1, 0), ...
        "freq_mhz", 0, "targets", struct("name", {}, "pose", {}, "intensity", {}));
    info.missing = names(~isfile(fullfile(folder, names)));
    if ~isempty(info.missing)
        return
    end
    maps = load(fullfile(folder, "SOL_ScalpMaps.mat"), "alabels", "scalpMaps_faces");
    inputs = load(fullfile(folder, "mSOUND_inputs.mat"), "FREQ", "CENTER_mv");
    labels = string(maps.alabels);
    faces = double(maps.scalpMaps_faces);
    if size(faces, 1) ~= size(inputs.CENTER_mv, 1) && size(faces, 2) == size(inputs.CENTER_mv, 1)
        faces = faces.';
    end
    for index = 1:min(numel(labels), size(faces, 2))
        column = faces(:, index);
        column(~isfinite(column)) = -inf;
        [intensity, pose] = max(column);
        info.targets(end + 1) = struct("name", labels(index), "pose", pose, "intensity", intensity);
    end
    info.freq_mhz = freq_mhz(inputs.FREQ);
    info.ready = true;
end

function mhz = freq_mhz(raw)
    value = double(raw(1));
    if value > 10000
        mhz = value / 1e6;
    elseif value > 20
        mhz = value / 1e3;
    else
        mhz = value;
    end
end
