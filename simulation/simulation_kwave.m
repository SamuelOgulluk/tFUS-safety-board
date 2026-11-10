function report = simulation_kwave(shot)
% Full-wave k-Wave through Chris: reflections, loss, and nonlinearity.
    if nargin < 1
        shot = [];
    end
    here = fileparts(mfilename("fullpath"));
    gui = fileparts(here);
    addpath(here);
    addpath(fullfile(gui, "vendor", "tFUS_neuronavigation", "Library"));
    kwave = find_kwave();
    out = fullfile(gui, "reports", "simulation_detailed");
    if ~isfolder(out)
        mkdir(out);
    end
    name = "kspaceFirstOrder-OMP";
    if ispc
        name = name + ".exe";
    end
    binary = char(fullfile(kwave, "binaries", name));
    if ~isfile(binary)
        error("%s is missing from the k-Wave binaries folder.", name);
    end

    data = simulation_data();
    shot = simulation_shot(shot, data);
    roc = shot.focus_mm * 1e-3;
    diameter = shot.aperture_mm * 1e-3;
    sagitta = roc - sqrt(roc ^ 2 - (diameter / 2) ^ 2);
    geometric_m = roc - sagitta;
    [head, pose] = simulation_head(gui, shot, geometric_m, data);

    freq = shot.f_mhz * 1e6;
    ppw = 8;
    dx = data.water.c / (ppw * freq);
    cfl = 0.3;
    dt = cfl * dx / data.bone.c;
    ppp = ceil(1 / (freq * dt));
    dt = 1 / (ppp * freq);
    travel = (roc + 0.025) / data.water.c;
    window = 6 / freq;
    t_end = travel + 40e-6 + window;
    nt = ceil(t_end / dt);

    margin = 20 * dx;
    axial = margin + roc + 0.025;
    lateral = diameter + 0.030;
    nx = roundEven(axial / dx);
    ny = roundEven(lateral / dx);
    nz = ny;
    kgrid = kWaveGrid(nx, dx, ny, dx, nz, dx);
    kgrid.setTime(nt, dt);
    fprintf("k-Wave grid %d x %d x %d, dx %.3f mm, %d steps, CFL bone %.2f\n", nx, ny, nz, dx * 1e3, nt, data.bone.c * dt / dx);

    vertex = [kgrid.x_vec(1) + margin, 0, 0];
    focus_pos = vertex + [roc, 0, 0];
    x_rim = vertex(1) + sagitta;
    [medium, poro_grid] = skull_on_grid(kgrid, head, pose, data, x_rim);

    p_surface = source_pressure(shot, data, roc, diameter, freq);
    [sensor_data, p_surface] = propagate(kgrid, medium, vertex, roc, diameter, focus_pos, freq, p_surface, binary, shot);
    report = score_kwave(shot, data, pose, kgrid, medium, poro_grid, sensor_data, p_surface, focus_pos, x_rim);
    save_kwave_figures(out, kgrid, medium, head, pose, report, x_rim);
    report = rmfield(report, ["p_compress", "p_rare", "p_amp", "poro_grid"]);
    save(fullfile(out, "simulation_kwave.mat"), "report", "-v7.3");
end

function [sensor_data, p_surface] = propagate(kgrid, medium, vertex, roc, diameter, focus_pos, freq, p_surface, binary, shot)
% One or two marches. The second corrects the drive so the target is near the command.
    for pass = 1:2
        fprintf("k-Wave pass %d, surface pressure %.3f MPa\n", pass, p_surface / 1e6);
        sensor_data = one_march(kgrid, medium, vertex, roc, diameter, focus_pos, freq, p_surface, binary);
        target = target_amplitude(kgrid, sensor_data, focus_pos);
        ratio = (shot.p_mpa * 1e6) / max(target, eps);
        fprintf("Target amplitude %.3f MPa\n", target / 1e6);
        if abs(ratio - 1) < 0.08 || pass == 2
            break
        end
        p_surface = p_surface * ratio;
    end
end

function sensor_data = one_march(kgrid, medium, vertex, roc, diameter, focus_pos, freq, p_surface, binary)
    signal = createCWSignals(kgrid.t_array, freq, p_surface, 0);
    array = kWaveArray("BLITolerance", 0.05, "UpsamplingRate", 8, "SinglePrecision", true);
    array.addBowlElement(vertex, roc, diameter, focus_pos);
    source.p_mask = array.getArrayBinaryMask(kgrid);
    source.p = array.getDistributedSourceSignal(kgrid, signal);
    [fx, fy, fz] = focus_index(kgrid, focus_pos);
    sensor.mask = zeros(kgrid.Nx, kgrid.Ny, kgrid.Nz);
    sensor.mask(fx, fy, fz) = 1;
    sensor.record = {'p', 'p_max_all', 'p_min_all'};
    sensor.record_start_index = 1;
    [folder, base, ext] = fileparts(binary);
    sensor_data = kspaceFirstOrder3DC(kgrid, medium, source, sensor, ...
        'PMLSize', 20, 'PMLInside', false, 'PlotSim', false, ...
        'BinaryPath', [folder filesep], 'BinaryName', [base ext], 'VerboseLevel', 1);
end

function [medium, poro_grid] = skull_on_grid(kgrid, head, pose, data, x_rim)
    [xg, yg, zg] = ndgrid(kgrid.x_vec, kgrid.y_vec, kgrid.z_vec);
    beam = [yg(:), zg(:), xg(:) - x_rim];
    world = pose.center.' + beam * pose.R;
    por = head.Fporo(world(:, 1), world(:, 2), world(:, 3));
    mask = head.Fmask(world(:, 1), world(:, 2), world(:, 3));
    por(isnan(por)) = 1;
    mask(isnan(mask)) = 0;
    poro_grid = reshape(por, size(xg));
    tissue = reshape(mask, size(xg)) > 0.5;
    c = data.water.c * ones(size(poro_grid));
    rho = data.water.rho * ones(size(poro_grid));
    alpha = data.water.alpha * ones(size(poro_grid));
    bona = waterNonlinearity(20) * ones(size(poro_grid));
    c(tissue) = data.brain.c * poro_grid(tissue) + data.bone.c * (1 - poro_grid(tissue));
    rho(tissue) = data.brain.rho * poro_grid(tissue) + data.bone.rho * (1 - poro_grid(tissue));
    alpha(tissue) = data.brain.alpha * poro_grid(tissue) + data.bone.alpha * (1 - poro_grid(tissue));
    bona(tissue) = 7.1 * poro_grid(tissue) + 8.5 * (1 - poro_grid(tissue));
    medium.sound_speed = c;
    medium.density = rho;
    medium.alpha_coeff = alpha;
    medium.alpha_power = data.alpha_power;
    medium.BonA = bona;
    medium.sound_speed_ref = data.brain.c;
end

function p_surface = source_pressure(shot, data, roc, diameter, freq)
% Surface pressure whose water focus, times a first skull loss, matches the command.
    c = data.water.c;
    rho = data.water.rho;
    trial = 1e6;
    velocity = trial / (rho * c);
    p_focus = focusedBowlONeil(roc, diameter, velocity, freq, c, rho, roc, []);
    gain = p_focus / trial;
    p_surface = (shot.p_mpa * 1e6 / 0.45) / gain;
end

function value = target_amplitude(kgrid, sensor_data, focus_pos)
    [ix, iy, iz] = focus_index(kgrid, focus_pos);
    positive = sensor_data.p_max_all(ix, iy, iz);
    negative = -sensor_data.p_min_all(ix, iy, iz);
    value = 0.5 * (positive + negative);
end

function [ix, iy, iz] = focus_index(kgrid, focus_pos)
    [~, ix] = min(abs(kgrid.x_vec - focus_pos(1)));
    [~, iy] = min(abs(kgrid.y_vec - focus_pos(2)));
    [~, iz] = min(abs(kgrid.z_vec - focus_pos(3)));
end

function report = score_kwave(shot, data, pose, kgrid, medium, poro_grid, sensor_data, p_surface, focus_pos, x_rim)
    positive = double(sensor_data.p_max_all);
    negative = -double(sensor_data.p_min_all);
    amplitude = 0.5 * (positive + negative);
    soft = poro_grid > 0.7 & medium.density > (data.water.rho + data.brain.rho) / 2;
    bone = poro_grid < 0.4;
    rare_map = negative;
    rare_map(~soft) = 0;
    [p_rare, peak_index] = max(rare_map(:));
    [ix, iy, iz] = ind2sub(size(rare_map), peak_index);
    peak_beam = [kgrid.y_vec(iy); kgrid.z_vec(iz); kgrid.x_vec(ix) - x_rim];
    peak_world = pose.center + pose.R.' * peak_beam;
    isppa = (amplitude(ix, iy, iz) ^ 2) / (2 * medium.density(ix, iy, iz) * medium.sound_speed(ix, iy, iz)) / 1e4;
    duty = min(max(shot.prf_hz * shot.pulse_ms / 1000, 0), 1);
    [tx, ty, tz] = focus_index(kgrid, focus_pos);
    report = struct();
    report.solver = "k-Wave kspaceFirstOrder3D nonlinear full wave";
    report.shot = shot;
    report.target_name = pose.target_name;
    report.depth_mm = pose.depth_mm;
    report.gel_mm = pose.gel_mm;
    report.dx_mm = kgrid.dx * 1e3;
    report.p_surface_mpa = p_surface / 1e6;
    report.p_target_compress_mpa = positive(tx, ty, tz) / 1e6;
    report.p_target_rare_mpa = negative(tx, ty, tz) / 1e6;
    report.p_brain_compress_mpa = max(positive(soft)) / 1e6;
    report.p_brain_rare_mpa = p_rare / 1e6;
    report.p_bone_compress_mpa = max(positive(bone)) / 1e6;
    report.p_bone_rare_mpa = max(negative(bone)) / 1e6;
    report.peak_to_target_mm = norm(peak_world - pose.target_m) * 1e3;
    report.duty = duty;
    report.mi = (p_rare / 1e6) / sqrt(max(shot.f_mhz, 1e-9));
    report.mi_limit = data.limits.mi;
    report.isppa_w_cm2 = isppa;
    report.isppa_limit = data.limits.isppa;
    report.ispta_w_cm2 = isppa * duty;
    report.ispta_limit = data.limits.ispta;
    report.mi_ok = report.mi <= data.limits.mi;
    report.isppa_ok = isppa <= data.limits.isppa;
    report.ispta_ok = report.ispta_w_cm2 <= data.limits.ispta;
    report.passed = report.mi_ok && report.isppa_ok && report.ispta_ok;
    report.ix = ix;
    report.iy = iy;
    report.iz = iz;
    report.focus_axial_mm = simulation_focus(kgrid.x_vec(:) * 1e3, squeeze(amplitude(:, iy, iz)), ix);
    report.focus_lateral_mm = simulation_focus(kgrid.y_vec(:) * 1e3, squeeze(amplitude(ix, :, iz)).', iy);
    report.trace_us = kgrid.t_array(:).' * 1e6;
    report.trace_mpa = double(sensor_data.p(:).') / 1e6;
    report.steady_us = report.trace_us(end) - 6 / shot.f_mhz;
    report.tx = tx;
    report.ty = ty;
    report.tz = tz;
    report.p_compress = single(positive);
    report.p_rare = single(negative);
    report.p_amp = single(amplitude);
    report.poro_grid = single(poro_grid);
    fprintf("%s\n", report.solver);
    fprintf("Target compress %.3f MPa, rarefaction %.3f MPa\n", report.p_target_compress_mpa, report.p_target_rare_mpa);
    fprintf("Soft peak rarefaction %.3f MPa, %.1f mm away\n", report.p_brain_rare_mpa, report.peak_to_target_mm);
    fprintf("Skull compress %.3f MPa, rarefaction %.3f MPa\n", report.p_bone_compress_mpa, report.p_bone_rare_mpa);
    fprintf("-6 dB focus  axial %.1f mm, lateral %.1f mm\n", report.focus_axial_mm, report.focus_lateral_mm);
    fprintf("MI %.3f / %.2f\n", report.mi, report.mi_limit);
    fprintf("ISPPA %.3f / %.0f W/cm2\n", report.isppa_w_cm2, report.isppa_limit);
    fprintf("ISPTA %.4f / %.3f W/cm2\n", report.ispta_w_cm2, report.ispta_limit);
    if report.passed
        fprintf("Shot accepted by MI, ISPPA and ISPTA.\n");
    else
        fprintf("Shot rejected by MI, ISPPA or ISPTA.\n");
    end
end

function save_kwave_figures(out, kgrid, medium, head, pose, report, x_rim)
    x_mm = kgrid.x_vec(:) * 1e3;
    y_mm = kgrid.y_vec(:) * 1e3;
    amp = double(squeeze(report.p_amp(:, report.iy, :))) / 1e6;
    on_peak = double(squeeze(report.p_amp(:, report.iy, report.iz))) / 1e6;
    [~, axis_y] = min(abs(kgrid.y_vec));
    [~, axis_z] = min(abs(kgrid.z_vec));
    on_axis = double(squeeze(report.p_amp(:, axis_y, axis_z))) / 1e6;
    lateral = double(squeeze(report.p_amp(report.ix, :, report.iz))).';
    speed = squeeze(medium.sound_speed(:, report.iy, :));
    shade = double(squeeze(report.poro_grid(:, report.iy, :)));
    isppa = (double(squeeze(report.p_amp(:, report.iy, :))) .^ 2) ./ (2 * speed .* squeeze(medium.density(:, report.iy, :))) / 1e4;
    caption = sprintf("MI %.2f   ISPPA %.2f   ISPTA %.3f", report.mi, report.isppa_w_cm2, report.ispta_w_cm2);

    picture = struct();
    picture.axial_mm = x_mm;
    picture.lateral_mm = y_mm;
    picture.values = speed;
    picture.title = "Sound speed (m/s)";
    picture.xlabel = "Beam axis (mm)";
    picture.ylabel = "Lateral (mm)";
    simulation_picture(out, "kwave_speed.png", "speed", picture);

    picture.values = amp;
    picture.shade = shade;
    picture.title = "Pressure amplitude   " + caption;
    simulation_picture(out, "kwave_field.png", "pressure", picture);

    picture = struct();
    picture.axial_mm = x_mm;
    picture.on_peak = on_peak;
    picture.on_axis = on_axis;
    picture.lateral_mm = y_mm;
    picture.lateral = lateral(:);
    picture.half_mpa = max(lateral) / 2;
    picture.axial_span_mm = report.focus_axial_mm;
    picture.lateral_span_mm = report.focus_lateral_mm;
    simulation_picture(out, "kwave_profiles.png", "profiles", picture);

    picture = struct();
    picture.axial_mm = x_mm;
    picture.lateral_mm = y_mm;
    picture.values = isppa;
    picture.title = sprintf("ISPPA (W/cm2)   duty %.1f %%   ISPTA %.3f", report.duty * 100, report.ispta_w_cm2);
    picture.xlabel = "Beam axis (mm)";
    picture.ylabel = "Lateral (mm)";
    simulation_picture(out, "kwave_isppa.png", "isppa", picture);

    picture = struct();
    picture.t_us = report.trace_us;
    picture.p_mpa = report.trace_mpa;
    picture.steady_us = report.steady_us;
    picture.title = "Pressure at the geometric focus, steady cycles shaded";
    simulation_picture(out, "kwave_trace.png", "trace", picture);
    save_kwave_brain(out, kgrid, head, pose, report, x_rim, caption);
end

function save_kwave_brain(out, kgrid, head, pose, report, x_rim, caption)
    k = max(1, min(numel(head.z), round(pose.target_ijk(3))));
    [xs, ys] = ndgrid(head.x, head.y);
    world = [xs(:), ys(:), head.z(k) * ones(numel(xs), 1)];
    beam = (world - pose.center.') * pose.R.';
    sampler = griddedInterpolant({kgrid.x_vec, kgrid.y_vec, kgrid.z_vec}, double(report.p_amp), "linear", "none");
    pressure = sampler(x_rim + beam(:, 3), beam(:, 1), beam(:, 2));
    pressure(isnan(pressure)) = 0;
    pressure = reshape(pressure, size(xs)) / 1e6;
    labels = head.aseg(:, :, k).';
    skull = head.poro(:, :, k).' < 0.4;
    shade = 0.92 * ones(size(labels));
    tissue = labels > 0 & ~skull;
    shade(tissue) = 0.45 + 0.25 * mod(labels(tissue), 5) / 5;
    shade(labels == report.shot.target_label) = 0.72;
    shade(skull) = 0.08;
    beam_peak = [kgrid.y_vec(report.iy); kgrid.z_vec(report.iz); kgrid.x_vec(report.ix) - x_rim];
    peak_world = pose.center + pose.R.' * beam_peak;
    picture = struct();
    picture.x_mm = head.x(:) * 1e3;
    picture.y_mm = head.y(:) * 1e3;
    picture.shade = shade;
    picture.values = pressure.';
    picture.target_mm = pose.target_m(1:2).' * 1e3;
    picture.peak_mm = peak_world(1:2).' * 1e3;
    picture.title = sprintf("%s   rarefaction %.2f MPa, %.1f mm off target   %s", report.target_name, report.p_brain_rare_mpa, report.peak_to_target_mm, caption);
    picture.xlabel = "x (mm)";
    picture.ylabel = "y (mm)";
    simulation_picture(out, "kwave_brain.png", "brain", picture);
end

function kwave = find_kwave()
% k-Wave folder: already on the MATLAB path, or in the user's MATLAB folder.
    kwave = fileparts(which("kspaceFirstOrder3D"));
    if isempty(kwave)
        kwave = fullfile(userpath, "k-Wave");
        if ~isfile(fullfile(kwave, "kspaceFirstOrder3D.m"))
            error("k-Wave not found: add its folder to the MATLAB path.");
        end
        addpath(kwave);
    end
end
