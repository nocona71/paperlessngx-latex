use Cwd qw(abs_path);

my $project_root = $ENV{PAPERLESSNGX_ROOT} || abs_path(".");
require "$project_root/support/latexmkrc";
