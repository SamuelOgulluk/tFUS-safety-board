function data = simulation_data()
% Acoustic constants, safety ceilings, and the default shot.
    data.water = struct("c", 1482, "rho", 998, "alpha", 0.0022);
    data.brain = struct("c", 1546, "rho", 1046, "alpha", 0.5193);
    data.bone = struct("c", 3514, "rho", 1908, "alpha", 4.7385);
    data.ref = struct("c", 1540, "rho", 1000);
    data.beta = 0;
    data.alpha_power = 1.1;
    data.nrl_gamma = 0.1;
    data.nrl_alpha = 0.3;
    data.points_per_lambda = 5;
    data.limits = struct("mi", 1.9, "isppa", 190, "ispta", 0.720);
    data.tic_mw_per_cm = 40;
    data.subject = fullfile("data", "mri", "chris");
    data.label_id = [10, 49, 18, 54, 17, 53];
    data.label_name = ["Left_Thalamus", "Right_Thalamus", "Left_Amygdala", "Right_Amygdala", "Left_Hippocampus", "Right_Hippocampus"];
    data.shot = struct( ...
        "f_mhz", 0.50, "prf_hz", 10, "pulse_ms", 10, "duration_s", 40, "p_mpa", 0.40, ...
        "focus_mm", 80, "aperture_mm", 60, "standoff_mm", 3, "skull_mm", 6.5, "target_label", 10, ...
        "w0_mw", 0, "area_cm2", 0, "k_kpa_per_v", 0);
end
