function simulation_picture(out, name, kind, picture)
% One figure. kind selects speed, pressure, profiles, isppa, brain or trace.
    fig = figure("Visible", "off", "Color", "w");
    if kind == "trace"
        fig.Position = [40 40 900 360];
        draw_trace(picture);
    elseif kind == "profiles"
        fig.Position = [40 40 1100 420];
        draw_profiles(picture);
    else
        fig.Position = [40 40 720 640];
        draw_map(kind, picture);
    end
    set(findall(fig, "Type", "axes"), "Color", "w", "XColor", "k", "YColor", "k");
    exportgraphics(fig, fullfile(out, name), "Resolution", 140);
    close(fig);
end

function draw_map(kind, picture)
    if kind == "speed"
        imagesc(picture.axial_mm, picture.lateral_mm, picture.values.');
        title(picture.title);
        colorbar;
    elseif kind == "isppa"
        imagesc(picture.axial_mm, picture.lateral_mm, picture.values.');
        title(picture.title);
        colorbar;
    elseif kind == "pressure"
        image(picture.axial_mm, picture.lateral_mm, permute(pressure_rgb(picture.shade, picture.values), [2 1 3]));
        title(picture.title);
    else
        image(picture.x_mm, picture.y_mm, pressure_rgb(picture.shade, picture.values));
        hold on;
        plot(picture.target_mm(1), picture.target_mm(2), "c+", "MarkerSize", 14, "LineWidth", 1.6);
        if isfield(picture, "peak_mm")
            plot(picture.peak_mm(1), picture.peak_mm(2), "r+", "MarkerSize", 12, "LineWidth", 1.4);
        end
        title(picture.title);
    end
    set(gca, "YDir", "normal");
    axis image;
    xlabel(picture.xlabel);
    ylabel(picture.ylabel);
end

function draw_profiles(picture)
    tiledlayout(1, 2, "Padding", "compact", "TileSpacing", "compact");
    nexttile;
    plot(picture.axial_mm, picture.on_axis, "LineWidth", 1.2);
    hold on;
    plot(picture.axial_mm, picture.on_peak, "LineWidth", 1.4);
    xlabel("Beam axis (mm)");
    ylabel("MPa");
    legend("Geometric axis", "Through the peak", "Location", "best");
    title(sprintf("Axial   -6 dB %.1f mm", picture.axial_span_mm));
    nexttile;
    plot(picture.lateral_mm, picture.lateral, "LineWidth", 1.4);
    hold on;
    yline(picture.half_mpa, "--");
    xlabel("Lateral (mm)");
    ylabel("MPa");
    title(sprintf("Lateral   -6 dB %.1f mm", picture.lateral_span_mm));
end

function draw_trace(picture)
    hold on;
    patch([picture.steady_us, picture.t_us(end), picture.t_us(end), picture.steady_us], ...
        [min(picture.p_mpa), min(picture.p_mpa), max(picture.p_mpa), max(picture.p_mpa)], ...
        [1 0.85 0.85], "FaceAlpha", 0.35, "EdgeColor", "none");
    plot(picture.t_us, picture.p_mpa, "LineWidth", 1.1);
    xlabel("Time (us)");
    ylabel("MPa");
    title(picture.title);
end

function rgb = pressure_rgb(shade, values)
    if ndims(shade) == 2
        shade = repmat(shade, 1, 1, 3);
    end
    peak = max(values(:));
    heat = ind2rgb(uint8(min(values / max(peak, eps), 1) * 255), hot(256));
    weight = min(values / max(peak, eps), 1);
    rgb = shade .* (1 - weight) + heat .* weight;
end
