- Thursday November 5
{Added a solve PNP from open cv to get the rotation vectors, for that i had to see the time i took the photo, went to stellarium to that exact time down to seconds, and i know this is very mechanical but i would change it later, but after this, i went to ms paint and got the X and y coords for 4 points, i also got the RA and declination from stellarium for those 4 stars
and then calculated them in degrees and     K = np.array([
    [fx, 0, cx],
    [0, fy, cy],
    [0, 0, 1]
    ], dtype=np.float32)
    calacuted values for this extrinsic matrix and plugged in the pnp function to get the vectors}


- Wednesday November 11
{Finally getting the output streak from projecting the x y z, i also cleared that for an import inside the package i need to do .(filename) also i added some more arguments that i had to pass to satellite locator for it do project the poiints}


- Thursday November 19
{Foxed the point to point line thing in main.py but still have the duplicate streaks to fix out, but finally got the list of streaks from 3000 sats}

-Monday November 22
{feat(correlator): add bounding-box filter for finite trajectory matching

- Constrain streak endpoint correlation to the satellite's finite segment bounds (+/- 10px margin)
- Prevent infinite-line false positives across unrelated regions of the frame
- Rank valid candidates by lowest mean perpendicular distance for 1-to-1 matching
- added back topocentric .altaz
- will try inccreasing my lowest error to check what goes on since rn i got 0 satellites, maybe because of my exposure time but ill try}

- Tuesday November 24
{added a human readable f print and not sure why the output is like this - Streak Detected from Pixel L to A matches the trajectory of satellite ((np.int32(1091), np.int32(732)), (np.int32(1095), np.int32(463)))
where does the L and A come from
oh right  i swapped the variables assigning the final list and now it works}

- Monday November 30
{added a streak name close to the strak with color, removed the building from the thresh img to test, got confused with numpy indexeing of rows and columns, accidently oput it after hough lines functiomn and spent time wondering why isnt it working, checked different hardcoded things to fix next, and then also testing on other images,, i would also neeed more star images tonight to check my work against}

-wednesday December 9
{apparently the tera database that i needed to dowbload from a website was offline due to a cybersecurity issue so i had to go to internet archive lmao, even that didnt work, so downloaded from harvard servers.
tetra3 was written for NumPy 1.x and calls np.math, which was completely removed in NumPy 2.0+ (since np.math was just an alias for Python's built-in math module). more bad stuff that happened
this is the first time im seeing such a thing, downloading things made by the european space aganecy, downloading stuff from harvard, having to take care of 3 year old stuff 
its still failing, the ra, dec is still None. not sure why }

-Wednesday December 16
{finally used my itself with tetra to get the centroids, and star locations, so its not hardcoded anymore
although this took way too long, and i had to stop so much, because after minutes of waiting for data to generate, it generateed nothing, and i had to change my settings so many times.}\

-Tuesday December 22
{the database generator works fine, had the ai help me with the x cam, y and z cam, rotation vectors, and then using it to bridge the final result
- forgot to include the part where the name of the historical active json is just the time frame in time earth satellites
-forgot to change the hardcoded height and width in time earth satellties}


-Monday December 28
{found out that i had ignored a main import, and the output is again inally working, although only one yet, after increasing thr max area and increasing the match_radius, now will try to check if the result was real and not fake stuff
-Added a star check, and omg it looks so beautiful, im goonna add it to my readme but its job was t tests whether tetra3 and my camera model (R, K, and dist_coeffs) actually agree on where fixed stars belong, ignoring satellite timing, exposure length, and TLEs completely.
- added a Z cam cehck, since alt > 0 is not enoughm, as alt only filters for altiude abvoe the horizon but even then my phone can be in one direction while sats that are not even in the pic are coming in the pic
and apparently cv2 project points also dont check it since it projects 3d points onto 2d image by dividing sideways positon by depth, so it doesnt check if z is - or + 

- there is no timezone bug
- well turned out tetra 3 was doing a lazy job and identifying fake stars, and match radius let it choose far away stars from their actual position, the even the previous solves were right under the limit, so it quit trying again and again when it stumbled to a random sky image
- will try out some fixes now}

-Tuesday december 29
{added -  #Noise-adaptive cutoff for threshold image, using median absulte division rahter than standard deviation so no one stars takles the whole deviation for itself, and tweaked some settings for hough lines, and changed some read me
 addded distortin for distance coeff
 and added an angle difference check ompute the angle of the Hough segment and the angle of the predicted satellite track although it doesnt find any streaks rn
}