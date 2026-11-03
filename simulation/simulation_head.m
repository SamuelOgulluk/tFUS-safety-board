function [head, pose] = simulation_head(root, shot, geometric_m, data)
% Load Chris and place the transducer so the focus falls on the target.
    head = load_head(root, data);
    pose = aim_at_target(head, shot, geometric_m, data);
end

function head = load_head(root, data)
    folder = fullfile(root, data.subject);
    poro_file = load(fullfile(folder, "poro_resliced.mat"), "poro");
    mask_file = load(fullfile(folder, "hmask_resliced.mat"), "hmask");
    aseg_file = load(fullfile(folder, "aseg_resliced.mat"), "aseg");
    head.poro = double(poro_file.poro);
    head.hmask = double(mask_file.hmask);
    head.aseg = round(double(aseg_file.aseg));
    n = size(head.poro);
    head.x = ((1:n(1)) - (n(1) + 1) / 2) * 1e-3;
    head.y = ((1:n(2)) - (n(2) + 1) / 2) * 1e-3;
    head.z = ((1:n(3)) - (n(3) + 1) / 2) * 1e-3;
    head.Fporo = griddedInterpolant({head.x, head.y, head.z}, head.poro, "linear", "none");
    head.Fmask = griddedInterpolant({head.x, head.y, head.z}, head.hmask, "nearest", "none");
end

function pose = aim_at_target(head, shot, geometric_m, data)
    hit = find(head.aseg == shot.target_label);
    if isempty(hit)
        error("Aseg has no voxels for label %d.", shot.target_label);
    end
    [ii, jj, kk] = ind2sub(size(head.aseg), hit);
    pose.target_ijk = [mean(ii), mean(jj), mean(kk)];
    pose.target_m = [mean(head.x(ii)); mean(head.y(jj)); mean(head.z(kk))];
    pose.target_name = label_name(shot.target_label, data);
    count = 480;
    column = ((0:count - 1) + 0.5).';
    zz = 1 - 2 * column / count;
    radius = sqrt(max(1 - zz .^ 2, 0));
    theta = pi * (1 + sqrt(5)) * (column - 1);
    dirs = [radius .* cos(theta), radius .* sin(theta), zz];
    depth = nan(count, 1);
    bone = zeros(count, 1);
    active = true(count, 1);
    for step = 1:140
        pts = pose.target_m.' + dirs * (step * 1e-3);
        inside = head.Fmask(pts(:, 1), pts(:, 2), pts(:, 3)) > 0.5;
        por = head.Fporo(pts(:, 1), pts(:, 2), pts(:, 3));
        bone(active & inside & por < 0.5) = bone(active & inside & por < 0.5) + 1;
        left = active & ~inside;
        depth(left) = step - 1;
        active(left) = false;
        if ~any(active)
            break
        end
    end
    wanted = geometric_m * 1e3 - shot.standoff_mm;
    usable = depth >= 35 & depth <= wanted & bone >= 2 & bone <= 30;
    if ~any(usable)
        usable = depth >= 35 & depth <= 120 & bone >= 2;
    end
    score = abs(depth - wanted);
    score(~usable) = inf;
    [~, pick] = min(score);
    if ~isfinite(score(pick))
        error("No scalp path reaches label %d.", shot.target_label);
    end
    outward = dirs(pick, :).';
    depth_m = depth(pick) * 1e-3;
    if depth_m + shot.standoff_mm * 1e-3 < geometric_m
        pose.center = pose.target_m + outward * geometric_m;
        pose.gel_mm = (geometric_m - depth_m) * 1e3;
    else
        pose.center = pose.target_m + outward * (depth_m + shot.standoff_mm * 1e-3);
        pose.gel_mm = shot.standoff_mm;
    end
    pose.depth_mm = depth(pick);
    pose.normal = -outward;
    pose.R = compute_rot_matrix(pose.normal.', [0 0 1]);
end

function name = label_name(id, data)
    hit = find(data.label_id == id, 1, "first");
    if isempty(hit)
        name = "label_" + string(id);
    else
        name = data.label_name(hit);
    end
end
