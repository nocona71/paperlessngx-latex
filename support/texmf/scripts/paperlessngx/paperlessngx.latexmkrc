# Resolve the helper through the TeX installation's script search path.
use strict;
use warnings;
our ($pdflatex, $lualatex, $xelatex, $pdf_mode, $out_dir, $aux_dir);

my $paperlessngx_compile
  = `kpsewhich --format=texmfscripts paperlessngx-compile`;
chomp $paperlessngx_compile;
die "paperlessngx: cannot locate the installed compiler helper; "
  . "install the paperlessngx TDS package first\n"
  if !$paperlessngx_compile || !-f $paperlessngx_compile;

sub paperlessngx_shell_quote {
  my ($value) = @_;
  $value =~ s/'/'\\''/g;
  return "'$value'";
}

my $perl = paperlessngx_shell_quote($^X);
my $compile = paperlessngx_shell_quote($paperlessngx_compile);
$pdflatex = "$perl $compile pdflatex %O %S";
$lualatex = "$perl $compile lualatex %O %S";
$xelatex = "$perl $compile xelatex %O %S";
$pdf_mode = 1;
$out_dir = 'build';
$aux_dir = 'build';
