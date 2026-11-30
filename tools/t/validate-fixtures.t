use strict;
use warnings;

use Cwd qw(getcwd);
use File::Copy qw(copy);
use File::Path qw(make_path);
use File::Spec;
use File::Temp qw(tempdir);
use FindBin qw($RealBin);
use IPC::Open3 qw(open3);
use Symbol qw(gensym);
use Test::More;

my $root = tempdir(CLEANUP => 1);
my $checkout = File::Spec->catdir($root, 'checkout');
my $caller = File::Spec->catdir($root, 'caller');
my $tools = File::Spec->catdir($checkout, 'tools');
my $fixtures = File::Spec->catdir($checkout, 'fixtures');
my $schemas = File::Spec->catdir($checkout, 'schemas');
make_path($tools, $fixtures, $schemas, $caller);
my $validator = File::Spec->catfile($tools, 'validate-fixtures');
copy(File::Spec->catfile($RealBin, '..', 'validate-fixtures'), $validator)
    or die "copy validator: $!";

sub run_validator {
    my $previous = getcwd();
    chdir $caller or die "chdir $caller: $!";
    my ($input, $output);
    my $error = gensym();
    my $pid = open3($input, $output, $error, $^X, $validator);
    close $input;
    my ($stdout, $stderr);
    {
        local $/;
        $stdout = <$output> // '';
        $stderr = <$error> // '';
    }
    waitpid $pid, 0;
    my $status = $? >> 8;
    chdir $previous or die "chdir $previous: $!";
    return ($status, $stdout, $stderr);
}

sub write_file {
    my ($path, $contents) = @_;
    open my $fh, '>', $path or die "open $path: $!";
    print {$fh} $contents or die "write $path: $!";
    close $fh or die "close $path: $!";
}

my ($status, $stdout, $stderr) = run_validator();
is $status, 1, 'a checkout with empty fixture and schema directories fails';
like $stderr, qr/No fixture JSON files validated/, 'diagnoses the absent fixtures';
like $stderr, qr/No schema JSON files validated/, 'diagnoses the absent schemas';
unlike $stdout, qr/^OK:/m, 'does not advertise success for an empty tree';

write_file(File::Spec->catfile($fixtures, 'demo.json'), '{"description":"demo","input":{},"expected":{}}');
write_file(File::Spec->catfile($schemas, 'demo.json'), '{}');
($status, $stdout, $stderr) = run_validator();
is $status, 0, 'uses its own checkout from an unrelated working directory';
is $stdout, "OK: 1 fixtures and 1 schemas are structurally valid\n", 'checks both real JSON files';
is $stderr, '', 'reports no warnings for the valid tree';

done_testing;
