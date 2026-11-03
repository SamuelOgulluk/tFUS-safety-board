function report = simulation_metrics(shot, grid, pose, medium, poro_grid, P_skull, P_water, data, solver_name)
% Scale the field so the target sits at the commanded pressure, then score it.
    if nargin < 9
        solver_name = "mSOUND Forward3D_fund correction, no reflection";
    end
    mgrid = grid.mgrid;
    target_beam = pose.R * (pose.target_m - pose.center);
    p_target_rel = sample_beam(mgrid, P_skull, target_beam);
    scale = (shot.p_mpa * 1e6) / max(p_target_rel, eps);
    p_abs = abs(P_skull * scale);
    p_water_abs = abs(P_water * scale);
    % Porosity is 1 in the gel too, so the peak has to sit in tissue.
    soft = poro_grid > 0.7 & medium.rho > (data.water.rho + data.brain.rho) / 2;
    p_soft = p_abs;
    p_soft(~soft) = 0;
    [p_brain, peak_index] = max(p_soft(:));
    [ix, iy, iz] = ind2sub(size(p_abs), peak_index);
    peak_beam = [mgrid.x(ix); mgrid.y(iy); mgrid.z(iz)];
    peak_world = pose.center + pose.R.' * peak_beam;
    p_at_target = sample_beam(mgrid, p_abs, target_beam);
    p_water = sample_beam(mgrid, p_water_abs, target_beam);
    bone = poro_grid < 0.4;
    if any(bone(:))
        p_bone = max(p_abs(bone));
    else
        p_bone = 0;
    end
    duty = min(max(shot.prf_hz * shot.pulse_ms / 1000, 0), 1);
    isppa = (p_brain ^ 2) / (2 * medium.rho(ix, iy, iz) * medium.c(ix, iy, iz)) / 1e4;
    isppa_ref = (p_brain ^ 2) / (2 * data.ref.rho * data.ref.c) / 1e4;
    ispta = isppa * duty;
    mi = (p_brain / 1e6) / sqrt(max(shot.f_mhz, 1e-9));
    [tic, d_eq] = cranial_tic(shot.w0_mw, shot.area_cm2, data.tic_mw_per_cm);
    voltage = 0;
    if shot.k_kpa_per_v > 0
        voltage = (shot.p_mpa * 1000) / shot.k_kpa_per_v;
    end
    report = struct();
    report.shot = shot;
    report.solver = string(solver_name);
    report.target_name = pose.target_name;
    report.depth_mm = pose.depth_mm;
    report.gel_mm = pose.gel_mm;
    report.target_m = pose.target_m.';
    report.dx_mm = grid.dx * 1e3;
    report.geometric_focus_mm = grid.geometric_mm;
    report.peak_mm = peak_world.' * 1e3;
    report.peak_to_target_mm = norm(peak_world - pose.target_m) * 1e3;
    report.p_target_mpa = p_at_target / 1e6;
    report.p_brain_mpa = p_brain / 1e6;
    report.p_water_mpa = p_water / 1e6;
    report.p_bone_mpa = p_bone / 1e6;
    report.transmission = p_at_target / max(p_water, eps);
    report.duty = duty;
    report.mi = mi;
    report.mi_limit = data.limits.mi;
    report.isppa_w_cm2 = isppa;
    report.isppa_ref_w_cm2 = isppa_ref;
    report.isppa_limit = data.limits.isppa;
    report.ispta_w_cm2 = ispta;
    report.ispta_limit = data.limits.ispta;
    report.tic = tic;
    report.d_eq_cm = d_eq;
    report.voltage_v = voltage;
    report.mi_ok = mi <= data.limits.mi;
    report.isppa_ok = isppa <= data.limits.isppa;
    report.ispta_ok = ispta <= data.limits.ispta;
    report.passed = report.mi_ok && report.isppa_ok && report.ispta_ok;
    report.ix = ix;
    report.iy = iy;
    report.iz = iz;
    report.focus_axial_mm = simulation_focus(mgrid.z(:) * 1e3, squeeze(p_abs(ix, iy, :)), iz);
    report.focus_lateral_mm = simulation_focus(mgrid.x(:) * 1e3, squeeze(p_abs(:, iy, iz)), ix);
    report.p_abs = p_abs;
    report.p_water_abs = p_water_abs;
    print_report(report);
end

function value = sample_beam(mgrid, field, beam)
    if ~isreal(field)
        field = abs(field);
    end
    sampler = griddedInterpolant({mgrid.x, mgrid.y, mgrid.z}, field, "linear", "none");
    value = sampler(beam(1), beam(2), beam(3));
    if isempty(value) || ~isfinite(value)
        value = 0;
    end
end

function [tic, diameter] = cranial_tic(w0_mw, area_cm2, mw_per_cm)
    tic = NaN;
    diameter = NaN;
    if w0_mw <= 0 || area_cm2 <= 0
        return
    end
    diameter = sqrt(4 * area_cm2 / pi);
    tic = w0_mw / (mw_per_cm * diameter);
end

function print_report(report)
    fprintf("%s\n", report.solver);
    fprintf("Target %s, scalp path %.0f mm, gel %.1f mm\n", report.target_name, report.depth_mm, report.gel_mm);
    fprintf("Pressure at target %.3f MPa, soft-tissue peak %.3f MPa, %.1f mm away\n", report.p_target_mpa, report.p_brain_mpa, report.peak_to_target_mm);
    fprintf("-6 dB focus  axial %.1f mm, lateral %.1f mm\n", report.focus_axial_mm, report.focus_lateral_mm);
    fprintf("Same source in water, at the target: %.3f MPa, transmission %.3f\n", report.p_water_mpa, report.transmission);
    fprintf("Peak in skull   %.3f MPa\n", report.p_bone_mpa);
    fprintf("MI    %.3f / %.2f\n", report.mi, report.mi_limit);
    fprintf("ISPPA %.3f / %.0f W/cm2\n", report.isppa_w_cm2, report.isppa_limit);
    fprintf("ISPTA %.4f / %.3f W/cm2\n", report.ispta_w_cm2, report.ispta_limit);
    fprintf("Duty  %.2f %%    duration %.1f s\n", report.duty * 100, report.shot.duration_s);
    if report.passed
        fprintf("Shot accepted by MI, ISPPA and ISPTA.\n");
    else
        fprintf("Shot rejected by MI, ISPPA or ISPTA.\n");
    end
end
