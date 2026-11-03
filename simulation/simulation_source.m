function source = simulation_source(mgrid, sagitta, focus, radius, data, freq)
% Rayleigh-Sommerfeld pressure on the bowl exit plane, then unit peak.
    [plane_x, plane_y] = ndgrid(mgrid.x, mgrid.y);
    ds = min(data.water.c / freq / 3, 1.2e-3);
    axis_1 = -radius:ds:radius;
    [xx, yy] = ndgrid(axis_1, axis_1);
    rho_s = sqrt(xx .^ 2 + yy .^ 2);
    keep = rho_s < radius * 0.995;
    rho_k = rho_s(keep);
    z = focus - sqrt(focus ^ 2 - rho_k .^ 2);
    cos_n = sqrt(focus ^ 2 - rho_k .^ 2) / focus;
    points = [xx(keep), yy(keep), z];
    amp = ds ^ 2 ./ max(cos_n, 0.2);
    omega = 2 * pi * freq;
    obs_x = plane_x(:);
    obs_y = plane_y(:);
    obs_z = sagitta * ones(numel(obs_x), 1);
    pressure = zeros(numel(obs_x), 1);
    step = 200;
    c = data.water.c;
    rho = data.water.rho;
    for start = 1:step:size(points, 1)
        stop = min(start + step - 1, size(points, 1));
        dx = obs_x - points(start:stop, 1).';
        dy = obs_y - points(start:stop, 2).';
        dz = obs_z - points(start:stop, 3).';
        distance = sqrt(dx .^ 2 + dy .^ 2 + dz .^ 2);
        kernel = 1j * rho * c * omega / (2 * pi) .* exp(-1j * omega * distance / c) ./ max(distance, 1e-5);
        pressure = pressure + kernel * amp(start:stop);
    end
    source = reshape(pressure, size(plane_x));
    source = source / max(abs(source(:)));
end
