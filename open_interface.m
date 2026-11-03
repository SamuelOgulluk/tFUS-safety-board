function app = open_interface
% Adds the interface folder and opens the operator window.
    root = fileparts(mfilename("fullpath"));
    addpath(fullfile(root, "interface"));
    if nargout == 0
        tfus_operator;
    else
        app = tfus_operator();
    end
end
