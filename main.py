from dify_plugin import DifyPluginEnv, Plugin

# A rank scan waits up to 5 minutes for its results.
plugin = Plugin(DifyPluginEnv(MAX_REQUEST_TIMEOUT=360))

if __name__ == "__main__":
    plugin.run()
