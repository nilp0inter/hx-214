{
  description = "HX-214 SolidCraft and OpenCascade toolchain";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/39b5f66b5e5b20ccd09f8bb68dfb44126068fe94";
  outputs = { nixpkgs, ... }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      baseShell = {
        packages = with pkgs; [
          solidcraft
          python314
          python314Packages.debugpy
          uv
          ruff
          pyright
          nil
          nixpkgs-fmt
        ];
        UV_PYTHON = "${pkgs.python314}/bin/python3";
        LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath (with pkgs; [
          stdenv.cc.cc.lib libGL expat libX11 libxcb libSM libICE libXext zlib
        ]);
      };
    in
    {
      devShells.${system} = {
        default = pkgs.mkShellNoCC baseShell;
        ci = pkgs.mkShellNoCC (baseShell // {
          VK_DRIVER_FILES = "${pkgs.mesa}/share/vulkan/icd.d/lvp_icd.x86_64.json";
        });
      };
    };
}
