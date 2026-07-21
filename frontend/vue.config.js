module.exports = {
  devServer: {
    port: 8081,
    proxy: {
      "/api": {
        target: process.env.VUE_APP_API_BASE || "http://localhost:8080",
        changeOrigin: true
      }
    }
  }
}
