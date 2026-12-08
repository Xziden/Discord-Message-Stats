{ pkgs ? import <nixpkgs> { } }:

let
  python = pkgs.python3.withPackages (ps: with ps; [
    pandas
    plotly
    dash
  ]);
in
pkgs.mkShell {
  # nodejs + pnpm are only needed to rebuild the Rewind page in web/
  packages = [ python pkgs.nodejs pkgs.pnpm ];

  shellHook = ''
    echo "Discord-Message-Stats dev shell: $(python --version), node $(node --version), pnpm $(pnpm --version)"
  '';
}
