function simulation_figures(out, mgrid, medium, poro_grid, head, pose, report)
% Maps, profiles and the anatomical slice. The waveform is the steady amplitude.
    z_mm = mgrid.z(:) * 1e3;
    x_mm = mgrid.x(:) * 1e3;
    [~, axis_x] = min(abs(mgrid.x));
    [~, axis_y] = min(abs(mgrid.y));
    pressure = squeeze(report.p_abs(:, report.iy, :)) / 1e6;
    on_peak = squeeze(report.p_abs(report.ix, report.iy, :)) / 1e6;
    on_axis = squeeze(report.p_abs(axis_x, axis_y, :)) / 1e6;
    lateral = squeeze(report.p_abs(:, report.iy, report.iz)) / 1e6;
    isppa = (squeeze(report.p_abs(:, report.iy, :)) .^ 2) ./ (2 * squeeze(medium.rho(:, report.iy, :)) .* squeeze(medium.c(:, report.iy, :))) / 1e4;
    speed = squeeze(medium.c(:, report.iy, :));
    shade = squeeze(poro_grid(:, report.iy, :));
    caption = sprintf("MI %.2f   ISPPA %.2f   ISPTA %.3f", report.mi, report.isppa_w_cm2, report.ispta_w_cm2);

    picture = struct();
    picture.axial_mm = z_mm;
    picture.lateral_mm = x_mm;
    picture.values = speed;
    picture.title = "Sound speed (m/s)";
    picture.xlabel = "z (mm)";
    picture.ylabel = "x (mm)";
    simulation_picture(out, "shot_speed.png", "speed", picture);

    picture.values = pressure;
    picture.shade = shade;
    picture.title = "Pressure amplitude on the skull and brain   " + caption;
    simulation_picture(out, "shot_field.png", "pressure", picture);

    picture = struct();
    picture.axial_mm = z_mm;
    picture.on_peak = on_peak;
    picture.on_axis = on_axis;
    picture.lateral_mm = x_mm;
    picture.lateral = lateral;
    picture.half_mpa = max(lateral) / 2;
    picture.axial_span_mm = report.focus_axial_mm;
    picture.lateral_span_mm = report.focus_lateral_mm;
    simulation_picture(out, "shot_profiles.png", "profiles", picture);

    picture = struct();
    picture.axial_mm = z_mm;
    picture.lateral_mm = x_mm;
    picture.values = isppa;
    picture.title = sprintf("ISPPA (W/cm2)   duty %.1f %%   ISPTA %.3f", report.duty * 100, report.ispta_w_cm2);
    picture.xlabel = "z (mm)";
    picture.ylabel = "x (mm)";
    simulation_picture(out, "shot_isppa.png", "isppa", picture);

    save_brain(out, head, pose, mgrid, report, caption);
end

function save_brain(out, head, pose, mgrid, report, caption)
    k = max(1, min(numel(head.z), round(pose.target_ijk(3))));
    [xs, ys] = ndgrid(head.x, head.y);
    world = [xs(:), ys(:), head.z(k) * ones(numel(xs), 1)];
    beam = (world - pose.center.') * pose.R.';
    sampler = griddedInterpolant({mgrid.x, mgrid.y, mgrid.z}, report.p_abs, "linear", "none");
    pressure = sampler(beam(:, 1), beam(:, 2), beam(:, 3));
    pressure(isnan(pressure)) = 0;
    pressure = reshape(pressure, size(xs)) / 1e6;
    labels = head.aseg(:, :, k).';
    skull = head.poro(:, :, k).' < 0.4;
    shade = 0.92 * ones(size(labels));
    tissue = labels > 0 & ~skull;
    shade(tissue) = 0.45 + 0.25 * mod(labels(tissue), 5) / 5;
    shade(labels == report.shot.target_label) = 0.72;
    shade(skull) = 0.08;
    peak_world = report.peak_mm(:).' * 1e-3;
    picture = struct();
    picture.x_mm = head.x * 1e3;
    picture.y_mm = head.y * 1e3;
    picture.shade = shade;
    picture.values = pressure.';
    picture.target_mm = pose.target_m(1:2).' * 1e3;
    picture.peak_mm = peak_world(1:2) * 1e3;
    picture.title = sprintf("%s   peak %.2f MPa, %.1f mm off target   %s", report.target_name, report.p_brain_mpa, report.peak_to_target_mm, caption);
    picture.xlabel = "x (mm)";
    picture.ylabel = "y (mm)";
    simulation_picture(out, "shot_brain.png", "brain", picture);
end
