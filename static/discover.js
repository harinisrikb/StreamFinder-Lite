const movieGrid = document.getElementById("movieGrid");
const searchForm = document.getElementById("searchForm");
const searchInput = document.getElementById("searchInput");
const countrySelect = document.getElementById("country");
const sectionTitle = document.getElementById("sectionTitle");
const statusMessage = document.getElementById("statusMessage");
const resetButton = document.getElementById("resetButton");

const modal = document.getElementById("movieModal");
const modalContent = document.getElementById("modalContent");
const closeModal = document.getElementById("closeModal");

let selectedMovie = null;
let listRequest = 0;
let detailRequest = 0;

function escapeHTML(value) {
    return String(value ?? "").replace(
        /[&<>"']/g,
        character => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        })[character]
    );
}

function safeURL(value, allowedHost) {
    try {
        const url = new URL(value);

        if (
            url.protocol === "https:" &&
            url.hostname === allowedHost
        ) {
            return escapeHTML(url.href);
        }
    } catch (error) {
        return "";
    }

    return "";
}

async function fetchData(url) {

    const response = await fetch(url);
    const data = await response.json();

    if (!response.ok || data.error) {
        throw new Error(data.error || "Request failed");
    }

    return data;
}

function displayMovies(movies, grid = movieGrid) {

    grid.innerHTML = "";

    if (!movies.length) {
        statusMessage.textContent = "No movies found.";
        return;
    }

    statusMessage.textContent = "";

    movies.forEach(movie => {

        const card = document.createElement("button");

        card.className = "movie-card";
        card.type = "button";

        const poster = safeURL(
            movie.poster,
            "image.tmdb.org"
        );

        const posterHTML = poster
            ? `<img class="poster"
                    src="${poster}"
                    alt="${escapeHTML(movie.title)}"
                    loading="lazy">`
            : `<div class="poster no-poster">
                    No poster
               </div>`;

        const year = movie.release_date
            ? movie.release_date.slice(0, 4)
            : "Unknown";

        card.innerHTML = `
            ${posterHTML}

            <div class="movie-info">
                <div class="movie-title">
                    ${escapeHTML(movie.title)}
                </div>

                <div class="movie-meta">
                    <span>${escapeHTML(year)}</span>
                    <span class="rating">
                        \u2605 ${Number(movie.rating || 0).toFixed(1)}
                    </span>
                </div>
            </div>
        `;

        card.addEventListener("click", () => {
            showMovieDetails(movie);
        });

        grid.appendChild(card);
    });
}

async function loadTrending() {

    const requestId = ++listRequest;

    sectionTitle.textContent = "Trending Movies";
    statusMessage.textContent = "Loading trending movies...";
    movieGrid.innerHTML = "";
    resetButton.hidden = true;
    movieGrid.classList.remove("search-results");
    document.getElementById("ratedSection").hidden = false;
    movieGrid.innerHTML = '<div class="skeleton"></div>'.repeat(7);

    try {

        const movies = await fetchData("/api/trending");

        if (requestId !== listRequest) return;

        displayMovies(movies);
        setFeatured(movies);
        displayMovies([...movies].sort((a,b)=>Number(b.rating)-Number(a.rating)).slice(0,10), document.getElementById("ratedGrid"));

    } catch (error) {

        if (requestId !== listRequest) return;

        statusMessage.textContent =
            "Unable to load trending movies. Please try searching.";
    }
}

searchForm.addEventListener("submit", async event => {

    event.preventDefault();

    const query = searchInput.value.trim();

    if (!query) return;

    const requestId = ++listRequest;

    sectionTitle.textContent = `Search Results: ${query}`;
    statusMessage.textContent = "Searching movies...";
    movieGrid.innerHTML = "";
    resetButton.hidden = false;
    movieGrid.classList.add("search-results");
    document.getElementById("ratedSection").hidden = true;

    document.getElementById("movies").scrollIntoView({
        behavior: "smooth"
    });

    try {

        const movies = await fetchData(
            `/api/search?query=${encodeURIComponent(query)}`
        );

        if (requestId !== listRequest) return;

        displayMovies(movies);

    } catch (error) {

        if (requestId !== listRequest) return;

        statusMessage.textContent = error.message;
    }
});

resetButton.addEventListener("click", () => {

    searchInput.value = "";
    loadTrending();
});

function providerSection(title, providers) {

    if (!providers || !providers.length) {
        return "";
    }

    const items = providers.map(provider => {

        const logo = safeURL(
            `https://image.tmdb.org/t/p/w92${provider.logo_path || ""}`,
            "image.tmdb.org"
        );

        return `
            <div class="provider">

                ${provider.logo_path && logo
                    ? `<img src="${logo}" alt="">`
                    : ""}

                <span>
                    ${escapeHTML(provider.provider_name)}
                </span>

            </div>
        `;

    }).join("");

    return `
        <section class="provider-section">

            <h3>${escapeHTML(title)}</h3>

            <div class="providers">
                ${items}
            </div>

        </section>
    `;
}

async function showMovieDetails(movie) {

    selectedMovie = movie;

    const requestId = ++detailRequest;
    const country = countrySelect.value;

    const countryName =
        countrySelect.options[countrySelect.selectedIndex].text;

    const poster = safeURL(
        movie.poster,
        "image.tmdb.org"
    );

    modalContent.innerHTML = `
        <div class="detail-header">

            ${poster
                ? `<img class="detail-poster"
                        src="${poster}"
                        alt="${escapeHTML(movie.title)}">`
                : ""}

            <div class="detail-info">

                <h2>${escapeHTML(movie.title)}</h2>

                <p>
                    ${escapeHTML(movie.release_date || "")}
                    \u00b7 \u2605 ${Number(movie.rating || 0).toFixed(1)}
                </p>

                <p>
                    ${escapeHTML(movie.overview || "No description available.")}
                </p>

            </div>

        </div>

        <h2>Where to watch</h2>

        <p>Region: ${escapeHTML(countryName)}</p>

        <div id="providerResults">
            Loading availability...
        </div>
    `;

    if (!modal.open) {
        modal.showModal();
    }

    try {

        const availability = await fetchData(
            `/api/availability/${Number(movie.id)}?country=${encodeURIComponent(country)}`
        );

        if (requestId !== detailRequest || !modal.open) return;

        const sections = [
            providerSection(
                "Subscription",
                availability.subscription
            ),
            providerSection(
                "Rent",
                availability.rent
            ),
            providerSection(
                "Purchase",
                availability.buy
            ),
            providerSection(
                "Free",
                availability.free
            ),
            providerSection(
                "With Ads",
                availability.ads
            )
        ].join("");

        const link = safeURL(
            availability.link,
            "www.themoviedb.org"
        );

        document.getElementById("providerResults").innerHTML = `

            ${sections || `
                <p class="availability-note">
                    No availability information reported
                    for this region.
                </p>
            `}

            ${link ? `
                <a class="availability-link"
                   href="${link}"
                   target="_blank"
                   rel="noopener">
                    View availability details Γåù
                </a>
            ` : ""}

            <p class="availability-note">
                Availability data provided by JustWatch via TMDB.
                Catalogs may change.
            </p>
        `;

    } catch (error) {

        if (requestId !== detailRequest || !modal.open) return;

        document.getElementById("providerResults").textContent =
            error.message;
    }
}

closeModal.addEventListener("click", () => {
    modal.close();
});

modal.addEventListener("close", () => {
    detailRequest++;
    selectedMovie = null;
});

modal.addEventListener("click", event => {

    if (event.target === modal) {
        modal.close();
    }
});

countrySelect.addEventListener("change", () => {

    if (modal.open && selectedMovie) {
        showMovieDetails(selectedMovie);
    }
});

let featured = [], featureIndex = 0;
const el = id => document.getElementById(id);
function setFeatured(movies) {
    featured = movies.filter(m => safeURL(m.backdrop,"image.tmdb.org")).slice(0,5);
    if (!featured.length) featured = movies.slice(0,5);
    featureIndex = 0; renderFeature();
}
function renderFeature() {
    const m = featured[featureIndex]; if (!m) return;
    const art = safeURL(m.backdrop,"image.tmdb.org");
    el("hero").style.setProperty("--art", art ? `url("${art}")` : "none");
    el("featureTitle").textContent = m.title;
    el("featureMeta").textContent = `${(m.release_date || "").slice(0,4)}  •  TMDB ${Number(m.rating || 0).toFixed(1)}/10`;
    el("featureOverview").textContent = m.overview || "Explore streaming availability in your region.";
    el("heroCount").textContent = `${featureIndex+1} / ${featured.length}`;
    el("featureWatch").disabled = false; el("featureSave").disabled = false;
    el("saveStatus").textContent = "";
}
function moveFeature(n) { if(featured.length){featureIndex=(featureIndex+n+featured.length)%featured.length;renderFeature();} }
el("prevHero").onclick=()=>moveFeature(-1); el("nextHero").onclick=()=>moveFeature(1);
el("featureWatch").onclick=()=>{if(featured[featureIndex])showMovieDetails(featured[featureIndex]);};
el("featureSave").onclick=async()=>{
    const m=featured[featureIndex]; if(!m)return;
    const button=el("featureSave"); button.disabled=true;
    try { const response=await fetch("/api/watchlist/add",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({movie_id:Number(m.id),movie_title:m.title,poster:m.poster||"",rating:Number(m.rating||0),country:countrySelect.value})}); const data=await response.json(); el("saveStatus").textContent=response.ok&&data.success?"Added to your watchlist.":(data.error||data.message||"Unable to add; movie may already be saved."); } catch {el("saveStatus").textContent="Unable to save movie. Try again.";} finally{button.disabled=false;}
};
el("prevRow").onclick=()=>movieGrid.scrollBy({left:-movieGrid.clientWidth*.8,behavior:"smooth"});
el("nextRow").onclick=()=>movieGrid.scrollBy({left:movieGrid.clientWidth*.8,behavior:"smooth"});
loadTrending();
