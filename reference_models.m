function reference_models(sourceDir, outputDir)
% Read the two 2005 models. Only the in-memory instance gains a logging block.
if ~exist(outputDir,'dir'), mkdir(outputDir); end
for mode = ["rate","pilot"]
  m='llrv_attitude_control';
  if mode=="rate"
    m=[m '_nopilot'];
    block='Vehicle';
    duration='10';
  else
    block='Vehicle 2';
    duration='100';
  end
  assert(~bdIsLoaded(m),'Run in a clean MATLAB session');
  load_system(fullfile(sourceDir,[m '.mdl']));
  closeModel=onCleanup(@() close_system(m,0));
  add_block('simulink/Sinks/To Workspace',[m '/Trace'],'VariableName','TraceData','SaveFormat','Timeseries');
  add_line(m,[block '/1'],'Trace/1','autorouting','on');
  out=sim(m,'StopTime',duration,'MaxStep','0.001','RelTol','1e-7','AbsTol','1e-9','ReturnWorkspaceOutputs','on');
  t=out.TraceData.Time;
  y=out.TraceData.Data(:);
  writematrix([t y],fullfile(outputDir,[char(mode) '.csv']));
  fprintf('%s: end %g min %g max %g mean %g, N=%d\n',char(mode),y(end),min(y(t>=0.5*t(end))),max(y(t>=0.5*t(end))),mean(y(t>=0.5*t(end))),numel(t));
  clear closeModel
end
end
