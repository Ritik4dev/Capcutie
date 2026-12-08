"""Optional deployment targets for the reframe analyze pipeline.

These modules are NOT imported by the core library. `modal_app` needs the `[modal]`
extra (`pip install "reframe[modal]"`); importing it without `modal` installed raises
a clear error. Core (`reframe.analyze_video`, `reframe.get_backend`) never touches this.
"""
