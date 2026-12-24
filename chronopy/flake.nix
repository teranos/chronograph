{
  description = "chronopy: pyre with chronograph inside, so a node can draw a chart as a picture";

  inputs = {
    # 「[Fable 5.2] As otaripy's: q runs Debian 13 with glibc 2.41 and the tree carries no C」
    # 「[Fable 5.2] library of its own, so everything here is built against this release's」
    # 「[Fable 5.2] glibc 2.40. ci/glibc.sh reads every ELF in the tree against the box's.」
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-25.11";
    flake-utils.url = "github:numtide/flake-utils";
    pyre-src = {
      url = "github:teranos/pyre/3a98abbb389b10e634b106c51574478892e8075a";
      flake = false;
    };
    # 「[Fable 5.2] The protocol pyre builds against: the ref pyre's own flake names.」
    qntx-src = {
      url = "github:teranos/QNTX/e82dfab1927de922060a182f7e5faf3b4b88614e";
      flake = false;
    };
  };

  outputs =
    {
      self,
      nixpkgs,
      flake-utils,
      pyre-src,
      qntx-src,
    }:
    flake-utils.lib.eachSystem [ "x86_64-linux" "aarch64-linux" "aarch64-darwin" ] (
      system:
      let
        pkgs = import nixpkgs { inherit system; };
        inherit (pkgs) lib;

        # 「[Fable 5.2] The version. Compiled in, reported by the running plugin, and the」
        # 「[Fable 5.2] name the workflow's artifact is published under.」
        chronopyVersion = "0.1.2";

        # 「[Fable 5.2] chronograph as this repository holds it, and the fonts png() writes」
        # 「[Fable 5.2] with beside it: a picture carries its own letters.」
        chronographModule = pkgs.runCommand "chronograph-module-${chronopyVersion}" { } ''
          site=$out/${pkgs.python313.sitePackages}
          mkdir -p $site/chronograph_fonts
          cp ${../chronograph.py} $site/chronograph.py
          for face in DejaVuSans DejaVuSans-Bold DejaVuSansMono; do
            cp ${pkgs.dejavu_fonts}/share/fonts/truetype/$face.ttf $site/chronograph_fonts/
          done
        '';

        # 「[Fable 5.2] One tree with the interpreter's standard library, Pillow and」
        # 「[Fable 5.2] chronograph, as otaripy's is one. python313 first, so bin/python3 is」
        # 「[Fable 5.2] the interpreter's own and not a launcher naming a store path.」
        pythonEnv = pkgs.symlinkJoin {
          name = "chronopy-env";
          paths = [
            pkgs.python313
            pkgs.python313Packages.pillow
            chronographModule
          ];
        };

        outputHashes = {
          "qntx-ats-0.2.44" = "sha256-PnPMxYNQmtcNN0hGqqh6qf4Fz4EpVez6BHS2Zhzh9G0=";
          "sacred-error-0.1.0" = "sha256-mww+wXh9909UtBLWnX9kRM/PqmiWbUeRyaiqsEZYOjw=";
        };

        chronopy = pkgs.rustPlatform.buildRustPackage {
          pname = "qntx-chronopy-plugin";
          version = chronopyVersion;
          src = pyre-src;

          QNTX_PLUGIN_VERSION = chronopyVersion;

          cargoLock = {
            lockFile = "${pyre-src}/Cargo.lock";
            inherit outputHashes;
          };

          buildInputs = with pkgs; [
            protobuf
            pythonEnv
            openssl
          ];

          nativeBuildInputs = with pkgs; [
            pkg-config
            protobuf
            makeWrapper
          ];

          QNTX_PROTO_DIR = "${qntx-src}/plugin/grpc/protocol";
          PYO3_PYTHON = "${pythonEnv}/bin/python3";

          # 「[Fable 5.2] pyre's DIRE tests reach PyPI and the sandbox has no network.」
          doCheck = false;

          postInstall = ''
            mv $out/bin/pyre $out/bin/qntx-chronopy-plugin
          ''
          + lib.optionalString pkgs.stdenv.isLinux ''
            patchelf --set-rpath "${lib.makeLibraryPath [ pythonEnv ]}:$(patchelf --print-rpath $out/bin/qntx-chronopy-plugin)" \
              $out/bin/qntx-chronopy-plugin
          ''
          + lib.optionalString pkgs.stdenv.isDarwin ''
            install_name_tool -add_rpath "${lib.makeLibraryPath [ pythonEnv ]}" \
              $out/bin/qntx-chronopy-plugin
          ''
          + ''
            wrapProgram $out/bin/qntx-chronopy-plugin \
              --prefix PYTHONPATH : "${pythonEnv}/${pkgs.python313.sitePackages}" \
              --add-flags "--name chronopy"
          '';
        };
      in
      {
        packages = {
          default = chronopy;
          inherit chronopy;
          python = pythonEnv;
          # 「[Fable 5.2] The handler and the check that it draws, for the workflow to run」
          # 「[Fable 5.2] against the packaged tree on the target image.」
          draws-files = pkgs.runCommand "chronopy-draws-files" { } ''
            mkdir -p $out
            cp ${./tests/draws.py} $out/draws.py
            cp ${./handlers/chart.py} $out/chart.py
          '';
        };

        # 「[Fable 5.2] The handler's route, called as pyre calls it, draws a PNG with the」
        # 「[Fable 5.2] interpreter the plugin is built on.」
        checks.draws = pkgs.runCommand "chronopy-draws" { } ''
          export PYTHONPATH=${pythonEnv}/${pkgs.python313.sitePackages}
          ${pythonEnv}/bin/python3 ${./tests/draws.py} ${./handlers/chart.py} | tee $out
          grep -q -F 'every check held' $out
        '';
      }
    );
}
