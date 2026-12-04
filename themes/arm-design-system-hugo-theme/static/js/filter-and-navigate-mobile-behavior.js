/* Used in learning path navigation view */
/* Used in learning path list view */

function mobileFilterClickedSearch(btn_element) {
    if (btn_element.classList.contains('is-open')) {
        // Close filter options.
        
        btn_element.classList.remove("is-open"); // Edit btn element class
        btn_element.classList.remove("lg:u-show"); 

        btn_element.getElementsByTagName('i')[0].classList.remove('fa-times'); // alter filter icon
        btn_element.getElementsByTagName('i')[0].classList.add('fa-filter');  

        document.getElementById('filters-container').classList.add('u-hide');         // alter u-hide class on id 'filters-container' div to show filters
    }
    else {
        // Open filter options.
        
        btn_element.classList.add("is-open");
        btn_element.classList.add("lg:u-show"); 
        
        btn_element.getElementsByTagName('i')[0].classList.remove('fa-filter'); // alter filter icon
        btn_element.getElementsByTagName('i')[0].classList.add('fa-times');  

        document.getElementById('filters-container').classList.remove('u-hide');         // alter u-hide class on id 'filters-container' div to show filters
    }
}




function mobileFilterClickedContent(btn_element) {
    if (btn_element.classList.contains('is-open')) {
        // Close filter options.
        
        btn_element.classList.remove("is-open"); // Edit btn element class
        btn_element.classList.remove("lg:u-show"); 

        btn_element.getElementsByTagName('i')[0].classList.remove('fa-times'); // alter filter icon
        btn_element.getElementsByTagName('i')[0].classList.add('fa-list');  

        document.getElementById('filters-container').classList.add('u-hide');         // alter u-hide class on id 'filters-container' div to show filters
    }
    else {
        // Open filter options.
        
        btn_element.classList.add("is-open");
        btn_element.classList.add("lg:u-show"); 
        
        btn_element.getElementsByTagName('i')[0].classList.remove('fa-list'); // alter filter icon
        btn_element.getElementsByTagName('i')[0].classList.add('fa-times');  

        document.getElementById('filters-container').classList.remove('u-hide');         // alter u-hide class on id 'filters-container' div to show filters
    }
}

function initializeMobileAnchorOffset() {
    const headerContainer = document.querySelector('.content-head-container-mobile');
    if (!headerContainer) return;

    const header = headerContainer.querySelector('.content-head-mobile');
    const contentColumn = headerContainer.parentElement;
    let previousHeight;

    function updateAnchorOffset() {
        const height = header.getBoundingClientRect().height;
        if (height === 0 || height === previousHeight) return;
        previousHeight = height;

        const target = contentColumn.querySelector(':scope > .markdown-content-div :target');
        const oldOffset = target ? parseFloat(getComputedStyle(target).scrollMarginTop) : 0;
        const targetWasAligned = oldOffset > 0 && Math.abs(target.getBoundingClientRect().top - oldOffset) <= 1;

        contentColumn.style.setProperty('--mobile-content-header-height', `${height}px`);

        // If the browser already jumped to the fragment, keep it clear as the header grows.
        // Leave the scroll position alone once the reader has moved away from the anchor.
        if (targetWasAligned && parseFloat(getComputedStyle(target).scrollMarginTop) > oldOffset) {
            target.scrollIntoView({ block: 'start', inline: 'nearest' });
        }
    }

    updateAnchorOffset();
    if ('ResizeObserver' in window) {
        new ResizeObserver(updateAnchorOffset).observe(header, { box: 'border-box' });
    }
}

initializeMobileAnchorOffset();
