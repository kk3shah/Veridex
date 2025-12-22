/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    theme: {
        extend: {
            colors: {
                veridex: {
                    black: "#161616",
                    gray: "#595960",
                    red: "#D1292F",
                    amber: "#E9A826",
                    green: "#11805A",
                    bg: "#F5F5F5"
                }
            },
            fontFamily: {
                sans: ['Inter', 'sans-serif'],
                mono: ['JetBrains Mono', 'monospace'],
            }
        },
    },
    plugins: [],
}
