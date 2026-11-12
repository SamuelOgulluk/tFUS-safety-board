function out = safety_eval(protocol, limits)
% FDA check of one protocol in free-field water, optionally derated at depth_cm, independent of the subject.
    rho = limits.medium.rho_kg_m3;
    c = limits.medium.c_m_s;
    lim = limits.limits;
    f = protocol.f0_mhz;
    k = protocol.sensitivity_kpa_v;
    duty = protocol.prf_hz * protocol.pulse_ms / 1000;
    pressure = k * protocol.drive_v / 1000;
    depth = 0;
    if isfield(protocol, "depth_cm")
        depth = protocol.depth_cm;
    end
    alpha = 0.3;
    if isfield(limits, "derating_db_cm_mhz")
        alpha = limits.derating_db_cm_mhz;
    end
    factor = 10 ^ (-alpha * max(f, 0) * depth / 20);
    derated = pressure * factor;
    isppa = (derated * 1e6) ^ 2 / (2 * rho * c) / 1e4;
    ispta = isppa * duty * 1000;
    mi = derated / sqrt(max(f, eps));
    pmax = struct();
    pmax.mi = lim.mi.max * sqrt(max(f, 0));
    pmax.isppa = sqrt(lim.isppa.max * 1e4 * 2 * rho * c) / 1e6;
    if duty > 0
        pmax.ispta = sqrt(lim.ispta.max / 1000 * 1e4 * 2 * rho * c / duty) / 1e6;
    else
        pmax.ispta = inf;
    end
    pmax = structfun(@(value) value / factor, pmax, "UniformOutput", false);
    keys = ["mi", "isppa", "ispta"];
    values = struct("mi", mi, "isppa", isppa, "ispta", ispta);
    vmax = struct();
    ratio = struct();
    for key = keys
        if k > 0
            vmax.(key) = pmax.(key) * 1000 / k;
        else
            vmax.(key) = inf;
        end
        ratio.(key) = values.(key) / lim.(key).max;
    end
    [vLimit, at] = min([vmax.mi, vmax.isppa, vmax.ispta]);
    vThreshold = vLimit * (1 - protocol.margin_pct / 100);
    if isfinite(vThreshold)
        vThreshold = floor(round(vThreshold * 100, 6)) / 100;
    end
    errors = strings(1, 0);
    if f <= 0
        errors(end + 1) = "f0 must be positive.";
    end
    if k <= 0
        errors(end + 1) = "Enter the pressure per volt measured with the hydrophone.";
    end
    if protocol.prf_hz <= 0 || protocol.pulse_ms <= 0
        errors(end + 1) = "PRF and pulse duration must be positive.";
    elseif duty > 1
        errors(end + 1) = "The pulse is longer than the PRF period.";
    end
    if protocol.duration_s <= 0
        errors(end + 1) = "The sonication duration must be positive.";
    end
    if depth < 0
        errors(end + 1) = "The derating depth cannot be negative.";
    end
    if protocol.margin_pct < 0 || protocol.margin_pct >= 100
        errors(end + 1) = "The margin must be between 0 and 100 %.";
    end
    failures = strings(1, 0);
    for key = keys
        if values.(key) > lim.(key).max
            failures(end + 1) = sprintf("%s %.4g exceeds %.4g %s.", lim.(key).label, values.(key), lim.(key).max, lim.(key).unit); %#ok<AGROW>
        end
    end
    if isempty(errors) && protocol.drive_v > vThreshold
        failures(end + 1) = sprintf("Drive %.2f V is above %.2f V, where a FDA limit is exceeded.", protocol.drive_v, vThreshold);
    end
    out = struct( ...
        "duty", duty, "pressure_mpa", pressure, "derated_mpa", derated, "derating", factor, "mi", mi, "isppa", isppa, "ispta", ispta, ...
        "pulses", round(protocol.prf_hz * protocol.duration_s), "ratio", ratio, "pmax_mpa", pmax, "vmax", vmax, ...
        "binding", keys(at), "v_limit", vLimit, "v_threshold", vThreshold, ...
        "errors", errors, "failures", failures, "ok", isempty(errors) && isempty(failures));
end
